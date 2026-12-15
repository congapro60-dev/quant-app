import pytest

import class_race as cr


def plan():
    return cr.build_plan(
        race_id="NHDTB-11", student_code="HS-7F3K", ticker="FPT",
        thesis="Doanh thu tăng và định giá cần được kiểm tra thêm.",
        entry_rule="Chỉ mô phỏng khi luận điểm và nguồn còn phù hợp.",
        stop_rule="Thoát khi luận điểm bị vô hiệu; không vượt giới hạn đã ghi.",
        exit_rule="Chốt khi đạt điều kiện đã nêu hoặc khi dữ liệu thay đổi.",
        source="Báo cáo doanh nghiệp công khai",
        planned_entry_price=100, planned_at="2026-12-20 09:15", planned_quantity=10,
    )


def test_plan_round_trip_bounded():
    value = plan()
    assert cr.decode(cr.encode(value)) == value


def test_result_and_grade_ignore_profit_as_score():
    value = cr.build_result(plan(), entry_price=100, exit_price=1, quantity=10,
                            actual_entry_at="2026-12-20 09:20", actual_exit_at="2026-12-27 14:30",
                            data_source="Vietstock · 27/12/2026 14:30",
                            result_note="Kết quả giảm.", reflection="Cần kiểm tra rủi ro sớm hơn.")
    assert value["kind"] == "race_result"
    assert cr.grade(knowledge=8, reasoning=9, risk_control=7, reflection=10)["tong"] == 83.5


@pytest.mark.parametrize("bad", ["ten hoc sinh", "hs@example.com", "0912345678"])
def test_record_rejects_identity(bad):
    with pytest.raises(cr.RaceRecordError):
        p = plan()
        p["student_code"] = bad
        cr.encode(p)


def test_grade_rejects_out_of_range():
    with pytest.raises(cr.RaceRecordError):
        cr.grade(knowledge=11, reasoning=5, risk_control=5, reflection=5)


def test_result_rejects_zero_prices():
    with pytest.raises(cr.RaceRecordError):
        cr.build_result(plan(), entry_price=0, exit_price=1, quantity=1,
                        actual_entry_at="2026-12-20 09:20", actual_exit_at="2026-12-27 14:30",
                        data_source="Vietstock")
