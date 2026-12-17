import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def generate_recon_raw(n_contexts: int = 600, cands_per_ctx: int = 10) -> pd.DataFrame:
    """
    ACC-AI-01: Xếp hạng phương án đối soát ngân hàng.
    Sàn G0: >= 500 contexts, >= 2.000 candidates, >= 5.000 cặp có nhãn, >= 30% hard negatives.
    """
    customers = [f"CUST_{i:03d}" for i in range(1, 61)]
    base_date = datetime(2025, 1, 1)
    rows = []

    scenarios = [
        "happy_1_to_1",
        "bank_fee",               # Ca khó 1: Phí ngân hàng
        "same_amt_diff_cust",     # Ca khó 2: Cùng số tiền khác khách
        "multi_invoice_1_to_n",   # Ca khó 3: Gộp nhiều hóa đơn
        "wrong_currency",         # Ca khó 4: Sai tiền tệ
        "no_match",               # Ca khó 5: Chưa có bút toán (abstain/no-match)
        "combo_fee_and_multi",    # Tổ hợp >= 2 điều kiện khó cùng xuất hiện
    ]
    weights = [0.35, 0.12, 0.12, 0.12, 0.08, 0.11, 0.10]

    for ctx_idx in range(n_contexts):
        ctx_id = f"STMT_{ctx_idx:04d}"
        cust = random.choice(customers)
        stmt_date = base_date + timedelta(days=random.randint(0, 360))
        cutoff_ts = stmt_date + timedelta(hours=23, minutes=59)
        currency = "VND" if random.random() < 0.85 else "USD"
        base_amt = round(random.uniform(500, 50000), 2)
        scenario = random.choices(scenarios, weights=weights, k=1)[0]

        fee = round(random.uniform(2.0, 15.0), 2) if "fee" in scenario else 0.0
        stmt_amt = round(base_amt - fee, 2)
        stmt_desc = f"TT HD {cust} NGAY {stmt_date.strftime('%d/%m')}"

        for cand_idx in range(cands_per_ctx):
            cand_id = f"LEDGER_{ctx_idx:04d}_{cand_idx:02d}"
            is_pos = (cand_idx == 0) and (scenario not in ["no_match", "wrong_currency"])

            if is_pos:
                cand_cust = cust
                cand_curr = currency
                day_diff = random.randint(-3, 0)
                cand_date = stmt_date + timedelta(days=day_diff)
                if "multi" in scenario:
                    part1 = round(base_amt * 0.6, 2)
                    part2 = round(base_amt - part1, 2)
                    cand_amt = round(part1 + part2, 2)
                    ledger_ids = f"{cand_id}_A,{cand_id}_B"
                    cand_desc = f"INV {cand_cust} PART1+PART2"
                else:
                    cand_amt = base_amt
                    ledger_ids = cand_id
                    cand_desc = f"INV {cand_cust} REF {stmt_date.strftime('%m%Y')}"
                label = 1
                neg_type = "positive"
            else:
                if cand_idx in [1, 2, 3]:  # 30% hard negatives
                    neg_type = "hard_negative"
                    cand_cust = random.choice([c for c in customers if c != cust])
                    cand_amt = stmt_amt if cand_idx == 1 else round(stmt_amt + random.uniform(-25, 25), 2)
                    cand_curr = "USD" if (scenario == "wrong_currency" and cand_idx == 2) else currency
                    day_diff = random.randint(-10, 5)
                else:
                    neg_type = "easy_negative"
                    cand_cust = random.choice(customers)
                    cand_amt = round(random.uniform(100, 80000), 2)
                    cand_curr = currency
                    day_diff = random.randint(-45, 30)

                cand_date = stmt_date + timedelta(days=day_diff)
                ledger_ids = cand_id
                cand_desc = f"INV {cand_cust} GEN {cand_date.strftime('%d/%m')}"
                label = 0

            # Đảm bảo bút toán mở phải phát sinh trước thời điểm đối soát (cutoff_ts)
            if cand_date > cutoff_ts:
                cand_date = stmt_date - timedelta(days=1)

            rows.append(
                {
                    "context_id": ctx_id,
                    "group_entity": cust,
                    "scenario": scenario,
                    "cutoff_ts": cutoff_ts.isoformat(),
                    "stmt_date": stmt_date.strftime("%Y-%m-%d"),
                    "stmt_currency": currency,
                    "stmt_amount": stmt_amt,
                    "stmt_desc": stmt_desc,
                    "candidate_id": cand_id,
                    "ledger_ids": ledger_ids,
                    "ledger_date": cand_date.strftime("%Y-%m-%d"),
                    "ledger_currency": cand_curr,
                    "ledger_amount": cand_amt,
                    "ledger_desc": cand_desc,
                    "amt_diff": round(stmt_amt - cand_amt, 2),
                    "day_diff": (stmt_date - cand_date).days,
                    "currency_match": int(currency == cand_curr),
                    "neg_type": neg_type,
                    "label": label,
                }
            )

    return pd.DataFrame(rows)


def generate_cashflow_raw(n_series: int = 24, n_weeks: int = 116) -> pd.DataFrame:
    """
    ACC-AI-02: Dự báo dòng tiền theo đơn vị và kịch bản.
    Sàn G0: >= 20 chuỗi x 104 mốc tuần, 3 rolling folds và >= 12 mốc test cuối.
    """
    start_week = datetime(2024, 1, 1)
    rows = []

    for s_idx in range(n_series):
        unit_id = f"UNIT_{s_idx:02d}"
        base_in = random.uniform(20000, 100000)
        base_out = base_in * random.uniform(0.75, 0.95)
        balance = random.uniform(50000, 200000)
        # Ca khó 4: Thiếu lịch sử ở 3 đơn vị mới
        history_start_w = random.randint(40, 60) if s_idx >= 21 else 0

        for w in range(n_weeks):
            if w < history_start_w:
                continue

            week_dt = start_week + timedelta(weeks=w)
            is_holiday = int(week_dt.month in [1, 2, 5, 9] and week_dt.day <= 7)  # Ca khó 2: Kỳ nghỉ
            is_period_change = int(w in [51, 103])                                # Ca khó 5: Đổi kỳ kế toán

            # Hóa đơn mở & hạn thanh toán đã biết tại ngày chốt (as_of_date)
            open_ar_due = round(base_in * random.uniform(0.6, 1.1), 2)
            open_ap_due = round(base_out * random.uniform(0.6, 1.1), 2)

            # Ca khó 1: Khách trả một phần | Ca khó 3: Khoản lớn không lặp (one-off)
            partial_ratio = random.uniform(0.55, 0.85) if (w % 5 == 0) else random.uniform(0.90, 1.02)
            holiday_mult = 0.65 if is_holiday else 1.0
            one_off_out = round(base_out * 1.4, 2) if (w in [33, 78] and s_idx % 3 == 0) else 0.0

            inflow = max(0.0, round(open_ar_due * partial_ratio * holiday_mult + np.random.normal(0, base_in * 0.05), 2))
            outflow = max(0.0, round(open_ap_due * holiday_mult + one_off_out + np.random.normal(0, base_out * 0.04), 2))
            balance = round(balance + inflow - outflow, 2)

            rows.append(
                {
                    "unit_id": unit_id,
                    "week_idx": w,
                    "week_start": week_dt.strftime("%Y-%m-%d"),
                    "is_holiday": is_holiday,
                    "is_period_change": is_period_change,
                    "open_ar_due_asof": open_ar_due,
                    "open_ap_due_asof": open_ap_due,
                    "actual_inflow": inflow,
                    "actual_outflow": outflow,
                    "closing_balance": balance,
                }
            )

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df_recon = generate_recon_raw()
    df_cash = generate_cashflow_raw()

    recon_path = os.path.join(DATA_DIR, "raw_recon_pairs.csv")
    cash_path = os.path.join(DATA_DIR, "raw_cashflow_series.csv")

    df_recon.to_csv(recon_path, index=False)
    df_cash.to_csv(cash_path, index=False)

    print(f"[OK] Saved {recon_path}: {len(df_recon)} rows, {df_recon['context_id'].nunique()} contexts")
    print(f"[OK] Saved {cash_path}: {len(df_cash)} rows, {df_cash['unit_id'].nunique()} series")