"""Classroom race workspace: local-first plan, simulation handoff and review."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import class_race as cr

VIETSTOCK_URL = "https://dautruong.vietstock.vn/giao-dich"
VIETSTOCK_RANKING_URL = "https://dautruong.vietstock.vn/xep-hang"


def _enabled() -> bool:
    """Pilot gate; production stays off until classroom storage/Rules are ready."""
    if st.session_state.get("race_enabled") is True:
        return True
    try:
        return bool(st.secrets.get("class_race", {}).get("enabled", False))
    except Exception:
        return False


def _save_plan() -> None:
    try:
        st.session_state["class_race_plan"] = cr.build_plan(
            race_id=st.session_state["race_id"],
            student_code=st.session_state["race_student_code"],
            ticker=st.session_state["race_ticker"].upper(),
            thesis=st.session_state["race_thesis"],
            entry_rule=st.session_state["race_entry_rule"],
            stop_rule=st.session_state["race_stop_rule"],
            exit_rule=st.session_state["race_exit_rule"],
            source=st.session_state["race_source"],
            planned_entry_price=st.session_state["race_planned_entry_price"],
            planned_at=st.session_state["race_planned_at"],
            planned_quantity=st.session_state["race_planned_quantity"],
            price_unit=st.session_state["race_price_unit"],
        )
        st.session_state.pop("class_race_result", None)
        st.success("Đã lưu kế hoạch cục bộ. Tải phiếu trước khi mở Vietstock.")
    except cr.RaceRecordError as exc:
        st.warning(str(exc))


def _save_result(plan: dict) -> None:
    try:
        st.session_state["class_race_result"] = cr.build_result(
            plan,
            entry_price=st.session_state["race_entry_price"],
            exit_price=st.session_state["race_exit_price"],
            quantity=st.session_state["race_quantity"],
            actual_entry_at=st.session_state["race_actual_entry_at"],
            actual_exit_at=st.session_state["race_actual_exit_at"],
            data_source=st.session_state["race_data_source"],
            result_note=st.session_state["race_result_note"],
            reflection=st.session_state["race_reflection"],
        )
        st.success("Đã ghi nhận kết quả cục bộ. Gửi tệp cho giáo viên.")
    except cr.RaceRecordError as exc:
        st.warning(str(exc))


def _plan_form() -> None:
    st.markdown("#### Lập kế hoạch trước giao dịch")
    st.caption("Nhập mã ẩn danh lớp cấp. Không nhập họ tên, email, số điện thoại hay tài khoản giao dịch.")
    profile = st.session_state.get("self_profile") or {}
    session = st.session_state.get("self_session")
    account_code = getattr(session, "uid", "") if profile.get("kind") == "student" else ""
    with st.form("race_plan_form"):
        c1, c2, c3 = st.columns(3)
        c1.text_input("Mã cuộc đua", value="NHDTB-11", key="race_id")
        c2.text_input("Mã tài khoản ẩn danh", value=account_code, placeholder="Được hệ thống cấp", key="race_student_code",
                      disabled=bool(account_code), help="Không tự đổi mã tài khoản; GV dùng mã này để đối chiếu tệp.")
        c3.text_input("Mã cổ phiếu", placeholder="FPT", key="race_ticker")
        st.text_area("Luận điểm: vì sao chọn mã này?", key="race_thesis")
        c1, c2 = st.columns(2)
        c1.text_area("Điều kiện vào mô phỏng", key="race_entry_rule")
        c2.text_area("Điểm vô hiệu / giới hạn lỗ", key="race_stop_rule")
        st.text_area("Điều kiện thoát mô phỏng", key="race_exit_rule")
        st.text_input("Nguồn tham khảo", key="race_source")
        c1, c2, c3 = st.columns(3)
        c1.number_input("Giá dự kiến", min_value=0.000001, step=0.1, key="race_planned_entry_price")
        c2.text_input("Thời điểm dự kiến", placeholder="2026-12-20 09:15", key="race_planned_at")
        c3.number_input("Khối lượng dự kiến", min_value=1, step=1, value=1, key="race_planned_quantity")
        st.selectbox("Đơn vị giá", ["Nghìn VND/cổ phiếu"], key="race_price_unit")
        st.form_submit_button("Lập kế hoạch trước giao dịch", type="primary", on_click=_save_plan)


def _result_form(plan: dict) -> None:
    st.markdown("#### Ghi nhận kết quả cuộc đua")
    st.caption("Nhập kết quả mô phỏng từ Vietstock; đây không phải lệnh tiền thật.")
    with st.form("race_result_form"):
        c1, c2, c3 = st.columns(3)
        c1.number_input("Giá vào mô phỏng", min_value=0.0, step=0.1, key="race_entry_price")
        c2.number_input("Giá thoát mô phỏng", min_value=0.0, step=0.1, key="race_exit_price")
        c3.number_input("Khối lượng", min_value=1, step=1, value=1, key="race_quantity")
        c1, c2 = st.columns(2)
        c1.text_input("Thời điểm khớp vào", placeholder="2026-12-20 09:20", key="race_actual_entry_at")
        c2.text_input("Thời điểm khớp thoát", placeholder="2026-12-27 14:30", key="race_actual_exit_at")
        st.text_input("Nguồn kết quả / thời điểm chụp", placeholder="Vietstock · 27/12/2026 14:30", key="race_data_source")
        st.text_area("Kết quả quan sát được", key="race_result_note")
        st.text_area("Phản tư: dự đoán nào đúng/sai, lần sau sửa gì?", key="race_reflection")
        st.form_submit_button("Ghi nhận kết quả cuộc đua", type="primary", on_click=_save_result, args=(plan,))


def _downloads() -> None:
    plan = st.session_state.get("class_race_plan")
    result = st.session_state.get("class_race_result")
    if plan:
        st.download_button("Tải phiếu kế hoạch (.json)", cr.encode(plan),
                           file_name=f"ke_hoach_{plan['race_id']}_{plan['student_code']}.json",
                           mime="application/json", key="race_download_plan")
    if result:
        st.download_button("Tải phiếu kết quả (.json)", cr.encode(result),
                           file_name=f"ket_qua_{result['race_id']}_{result['student_code']}.json",
                           mime="application/json", key="race_download_result")


def _teacher_review() -> None:
    with st.expander("Giáo viên: nạp phiếu và chấm", expanded=False):
        st.caption("Nạp tệp của lớp mình. Chỉ xử lý trong phiên; chưa phải bảng lớp trực tuyến và không tự gửi Firebase.")
        uploads = st.file_uploader("Nạp phiếu kết quả (.json)", type=["json"], accept_multiple_files=True,
                                   key="race_teacher_upload")
        _teacher_review_records(uploads or [])


def _teacher_review_records(uploads) -> None:
    records = []
    for upload in uploads:
        try:
            record = cr.decode(upload.getvalue())
            if record["kind"] != "race_result":
                raise cr.RaceRecordError("Đây là phiếu kế hoạch, chưa phải phiếu kết quả.")
            records.append(record)
        except cr.RaceRecordError as exc:
            st.warning(f"{upload.name}: {exc}")
    if not records:
        return
    st.dataframe(pd.DataFrame([{
        "Mã HS": r["student_code"], "Mã cổ phiếu": r["ticker"],
        "Giá dự kiến": r["planned_entry_price"], "Giới hạn lỗ": r["stop_rule"],
        "Kết quả": r["result_note"], "Phản tư": r["reflection"],
    } for r in records]), width="stretch", hide_index=True)
    st.caption("Rubric chính thức: kiến thức 30%, lập luận 30%, rủi ro và nguồn 25%, nhật ký và phản tư 15%. Không chấm riêng lợi nhuận.")
    for record in records:
        key = record["student_code"] + "_" + record["race_id"]
        with st.expander(f"Chấm {record['student_code']} · {record['ticker']}"):
            c1, c2 = st.columns(2)
            knowledge = c1.number_input("Kiến thức (30%)", 0.0, 10.0, 0.0, step=0.5, key=f"race_knowledge_{key}")
            reasoning = c2.number_input("Lập luận (30%)", 0.0, 10.0, 0.0, step=0.5, key=f"race_reason_{key}")
            c3, c4 = st.columns(2)
            risk = c3.number_input("Rủi ro và nguồn (25%)", 0.0, 10.0, 0.0, step=0.5, key=f"race_risk_{key}")
            reflection = c4.number_input("Nhật ký và phản tư (15%)", 0.0, 10.0, 0.0, step=0.5, key=f"race_reflect_{key}")
            if st.button("Lưu điểm cục bộ", key=f"race_grade_{key}"):
                st.session_state.setdefault("race_grades", {})[key] = cr.grade(
                    knowledge=knowledge, reasoning=reasoning, risk_control=risk, reflection=reflection)
                st.success(f"Đã lưu điểm: {st.session_state['race_grades'][key]['tong']:.2f}/100.")


def render_class_race() -> None:
    if not _enabled():
        st.info("Cuộc đua lớp học đang ở chế độ chuẩn bị. Chưa mở cho học sinh dùng production.")
        return
    profile = st.session_state.get("self_profile") or {}
    if profile.get("kind") not in ("student", "teacher"):
        st.warning("Cuộc đua lớp học chỉ mở sau khi đăng nhập tài khoản HS/GV.")
        st.caption("Bản thử chưa phải bảng lớp trực tuyến; không dùng tài khoản khách để nhận bài.")
        return
    session = st.session_state.get("self_session")
    if not isinstance(getattr(session, "uid", None), str) or not session.uid:
        st.warning("Phiên đăng nhập chưa sẵn sàng. Hãy đăng nhập lại trước khi lập phiếu.")
        return
    st.subheader("Cuộc đua lớp học")
    st.info("Quant App giúp lập luận và phản tư. Vietstock chỉ dùng mô phỏng; không có lệnh tiền thật. Giá nhập theo nghìn VND/cổ phiếu.")
    c1, c2 = st.columns(2)
    c1.link_button("Mở Vietstock", VIETSTOCK_URL)
    c2.link_button("Xem bảng xếp hạng Vietstock", VIETSTOCK_RANKING_URL)
    st.caption("Bảng xếp hạng là bảng chung của Vietstock, không phải bảng riêng của lớp.")
    plan = st.session_state.get("class_race_plan")
    if not plan:
        _plan_form()
    else:
        st.success(f"Kế hoạch {plan['race_id']} · {plan['student_code']} · {plan['ticker']}")
        st.json(plan)
        _result_form(plan)
        _downloads()
    if profile.get("kind") == "teacher":
        st.divider()
        _teacher_review()
