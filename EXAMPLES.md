# EXAMPLES — Fixtures cho ACC-RQ-CORE-01 & ACC-AC-01 (PM-20)

1. Bút toán cân đối -> Gửi duyệt -> Duyệt & ghi sổ (`review_state`: draft -> submitted -> approved, `state`: draft -> posted).
2. Lệch Nợ/Có 0.01 (vượt tolerance) -> raise `ValidationError`.
3. Duyệt trùng / 2 request đồng thời -> `SELECT ... FOR UPDATE` + `approval_idempotency_key`, chỉ ghi sổ 1 lần.
4. Sửa/xóa trực tiếp bút toán `posted` -> raise `UserError`; `action_create_adjustment_entry()` tạo nháp gắn `adjustment_origin_move_id`.
5. Kỳ đã khóa -> ghi `review_hold_reason` và raise `UserError`.
