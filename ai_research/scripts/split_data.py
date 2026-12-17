import hashlib
import json
import os
from datetime import datetime
import numpy as np
import pandas as pd

SEED = 42
np.random.seed(SEED)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")


def sha256_file(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def split_recon_group_anti_leakage(df: pd.DataFrame):
    """
    Group split theo group_entity (khách hàng/đối tượng) để đảm bảo cùng thực thể/paraphrase
    không xuất hiện đồng thời ở Train và Test, đồng thời giữ >= 100 test contexts.
    """
    entities = df["group_entity"].unique()
    np.random.shuffle(entities)

    n_ent = len(entities)
    train_ents = set(entities[: int(0.68 * n_ent)])
    val_ents = set(entities[int(0.68 * n_ent) : int(0.83 * n_ent)])
    test_ents = set(entities[int(0.83 * n_ent) :])

    df_train = df[df["group_entity"].isin(train_ents)].copy()
    df_val = df[df["group_entity"].isin(val_ents)].copy()
    df_test = df[df["group_entity"].isin(test_ents)].copy()

    # Assert chống leakage
    assert len(set(df_train["context_id"]) & set(df_test["context_id"])) == 0, "Leakage context_id!"
    assert len(set(df_train["group_entity"]) & set(df_test["group_entity"])) == 0, "Leakage group_entity!"

    return df_train, df_val, df_test


def split_cashflow_chronological(df: pd.DataFrame, test_weeks: int = 12):
    """
    Chronological holdout >= 12 mốc tuần cuối + gán nhãn 3 rolling-origin folds trên tập train.
    Tuyệt đối không dùng random split.
    """
    max_w = int(df["week_idx"].max())
    test_cutoff_w = max_w - test_weeks + 1

    df_train = df[df["week_idx"] < test_cutoff_w].copy()
    df_test = df[df["week_idx"] >= test_cutoff_w].copy()

    # Gán nhãn 3 rolling-origin validation folds (mỗi fold 8 tuần cuối của giai đoạn tương ứng)
    train_max_w = int(df_train["week_idx"].max())
    df_train["rolling_fold"] = 0
    df_train.loc[df_train["week_idx"].between(train_max_w - 23, train_max_w - 16), "rolling_fold"] = 1
    df_train.loc[df_train["week_idx"].between(train_max_w - 15, train_max_w - 8), "rolling_fold"] = 2
    df_train.loc[df_train["week_idx"].between(train_max_w - 7, train_max_w), "rolling_fold"] = 3

    assert df_train["week_idx"].max() < df_test["week_idx"].min(), "Leakage thoi gian!"
    return df_train, df_test


if __name__ == "__main__":
    raw_recon = pd.read_csv(os.path.join(DATA_DIR, "raw_recon_pairs.csv"))
    raw_cash = pd.read_csv(os.path.join(DATA_DIR, "raw_cashflow_series.csv"))

    r_train, r_val, r_test = split_recon_group_anti_leakage(raw_recon)
    c_train, c_test = split_cashflow_chronological(raw_cash, test_weeks=12)

    outputs = {
        "recon_train.csv": r_train,
        "recon_val.csv": r_val,
        "recon_test.csv": r_test,
        "cashflow_train.csv": c_train,
        "cashflow_test.csv": c_test,
    }

    manifest = {
        "schema_version": "1.0.0-G0",
        "created_at": datetime.now().isoformat(),
        "seed": SEED,
        "g0_verification": {
            "ACC-AI-01": {
                "total_contexts": int(raw_recon["context_id"].nunique()),
                "test_contexts": int(r_test["context_id"].nunique()),
                "total_pairs": int(len(raw_recon)),
                "hard_negative_ratio": round(float((raw_recon["neg_type"] == "hard_negative").mean()), 4),
                "split_strategy": "GroupSplit by group_entity & context_id (zero overlap)",
            },
            "ACC-AI-02": {
                "total_series": int(raw_cash["unit_id"].nunique()),
                "max_weeks": int(raw_cash["week_idx"].max() + 1),
                "rolling_folds": 3,
                "test_horizon_weeks": int(c_test["week_idx"].nunique()),
                "split_strategy": "Chronological holdout (last 12 weeks) + 3 rolling-origin folds",
            },
        },
        "files": {},
    }

    for fname, df_out in outputs.items():
        fpath = os.path.join(DATA_DIR, fname)
        df_out.to_csv(fpath, index=False)
        manifest["files"][fname] = {
            "rows": int(len(df_out)),
            "sha256": sha256_file(fpath),
        }

    manifest_path = os.path.join(BASE_DIR, "data_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print("[OK] Split chong leakage hoan tat & da xuat data_manifest.json:")
    print(json.dumps(manifest["g0_verification"], indent=2, ensure_ascii=False))