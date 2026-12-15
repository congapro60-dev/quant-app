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
    )


def test_plan_round_trip_bounded():
    value = plan()
    assert cr.decode(cr.encode(value)) == value


def test_result_and_grade_ignore_profit_as_score():
    value = cr.build_result(plan(), entry_price=100, exit_price=1, quantity=10,
                            result_note="Kết quả giảm.", reflection="Cần kiểm tra rủi ro sớm hơn.")
    assert value["kind"] == "race_result"
    assert cr.grade(reasoning=8, risk_control=9, reflection=7, process=10)["tong"] == 85.0


@pytest.mark.parametrize("bad", ["ten hoc sinh", "hs@example.com", "0912345678"])
def test_record_rejects_identity(bad):
    with pytest.raises(cr.RaceRecordError):
        p = plan()
        p["student_code"] = bad
        cr.encode(p)


def test_grade_rejects_out_of_range():
    with pytest.raises(cr.RaceRecordError):
        cr.grade(reasoning=11, risk_control=5, reflection=5, process=5)


def test_result_rejects_zero_prices():
    with pytest.raises(cr.RaceRecordError):
        cr.build_result(plan(), entry_price=0, exit_price=1, quantity=1)
