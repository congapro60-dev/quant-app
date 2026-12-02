"""Bảng giá tải lên: đọc đúng, loại đúng, và chạy được phân tích chính."""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import price_file
from sample_data import make_sample_prices

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _raw(dates, **columns):
    return pd.DataFrame({"Ngày": dates, **columns})


@pytest.mark.parametrize("dates", [
    ["02/01/2024", "03/01/2024", "04/01/2024"],
    ["2024-01-02", "2024-01-03", "2024-01-04"],
    [20240102, 20240103, 20240104],
    list(pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])),
])
def test_date_formats_give_the_same_calendar(dates):
    table = price_file.to_price_table(_raw(dates, fpt=[1, 2, 3], vnindex=[10, 11, 12]))
    assert list(table.prices.index.strftime("%Y-%m-%d")) == ["2024-01-02", "2024-01-03", "2024-01-04"]
    assert list(table.prices.columns) == ["FPT", "VNINDEX"]


def test_rows_are_sorted_and_thousands_separators_read():
    raw = _raw(["04/01/2024", "02/01/2024", "03/01/2024"], VNINDEX=["1,203.5", "1,201", "1,202"])
    table = price_file.to_price_table(raw)
    assert list(table.prices["VNINDEX"]) == [1201.0, 1202.0, 1203.5]


def test_non_positive_prices_become_missing_not_filled():
    table = price_file.to_price_table(
        _raw(["02/01/2024", "03/01/2024", "04/01/2024"], FPT=[1, 0, -3])
    )
    assert table.prices["FPT"].notna().sum() == 1


def test_duplicate_dates_are_rejected():
    with pytest.raises(price_file.PriceFileError, match="lặp"):
        price_file.to_price_table(_raw(["02/01/2024", "02/01/2024"], FPT=[1, 2]))


def test_unreadable_dates_are_rejected():
    with pytest.raises(price_file.PriceFileError, match="cột ngày"):
        price_file.to_price_table(_raw(["a", "b", "c"], FPT=[1, 2, 3]))


def test_selection_needs_enough_sessions_and_labels_the_source():
    prices = make_sample_prices()
    with pytest.raises(price_file.PriceFileError, match="phiên"):
        price_file.select_prices(prices.head(40), ["FPT"], "VNINDEX",
                                 divide_assets_by_1000=False, file_name="a.csv")
    chosen = price_file.select_prices(prices, ["FPT"], "VNINDEX",
                                      divide_assets_by_1000=False, file_name="a.csv")
    assert list(chosen.columns) == ["FPT", "VNINDEX"]
    assert "a.csv" in chosen.attrs["fetch_report"]["source"]
    assert chosen.attrs["data_kind"] == "user_file"


def test_dong_prices_are_rescaled_for_assets_only():
    prices = make_sample_prices()
    prices[["FPT"]] *= 1000
    chosen = price_file.select_prices(prices, ["FPT"], "VNINDEX",
                                      divide_assets_by_1000=True, file_name="a.csv")
    assert chosen["FPT"].median() < 1000
    assert chosen["VNINDEX"].median() == pytest.approx(prices["VNINDEX"].median())


def test_template_round_trips_through_the_reader():
    table = price_file._read_table(price_file.template_csv(), "mau.csv", None)
    sample = make_sample_prices().round(2)
    assert list(table.prices.columns) == list(sample.columns)
    assert len(table.prices) == len(sample)
    assert table.prices.index[0] == sample.index[0]


def test_excel_upload_is_read():
    buffer = io.BytesIO()
    frame = make_sample_prices().round(2).reset_index(names="Ngày")
    frame.to_excel(buffer, index=False)
    table = price_file._read_table(buffer.getvalue(), "gia.xlsx", None)
    assert len(table.prices) == len(frame)


def test_app_analyses_prices_from_a_file(monkeypatch):
    chosen = price_file.select_prices(make_sample_prices(), ["CTG", "FPT"], "VNINDEX",
                                      divide_assets_by_1000=False, file_name="a.csv")
    monkeypatch.setattr(price_file, "render_file_source", lambda: chosen)
    app = AppTest.from_file(APP, default_timeout=180).run()
    assert not app.exception
    assert app.session_state["data_status"] == "ok"
    assert app.session_state["valid_assets"] == ["CTG", "FPT"]
    assert "a.csv" in app.session_state["data_source"]
    assert app.session_state["last_query"] is None


def test_history_file_can_be_reused_in_eviews(monkeypatch):
    chosen = price_file.select_prices(make_sample_prices(), ["CTG", "FPT"], "VNINDEX",
                                      divide_assets_by_1000=False, file_name="a.csv")
    monkeypatch.setattr(price_file, "render_file_source", lambda: chosen)
    app = AppTest.from_file(APP, default_timeout=180).run()
    stored = app.session_state["file_prices_table"]
    assert list(stored.columns) == ["Ngày", "CTG", "FPT", "VNINDEX"]
    assert app.session_state["eviews_data"].empty  # không tự ghi đè bảng EViews


def test_eviews_button_loads_the_history_file_on_click():
    import learning_modes as lmode

    table = make_sample_prices().reset_index(names="Ngày")
    app = AppTest.from_file(APP, default_timeout=180)
    app.session_state[lmode.MODE_KEY] = lmode.MODE_UNIVERSITY
    app.session_state[lmode.LEARNER_PROFILE_KEY] = {
        "grade_level": "sinh_vien", "knowledge_level": "co_ban", "goals": []}
    app.session_state["file_prices_table"] = table
    app.run()
    app.button(key="eviews_use_history_file").click().run()
    assert not app.exception
    assert list(app.session_state["eviews_data"].columns) == list(table.columns)
    assert len(app.session_state["eviews_data"]) == len(table)
