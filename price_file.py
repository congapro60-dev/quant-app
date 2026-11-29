"""Đọc bảng giá do người dùng tải lên (CSV/Excel) để chạy phân tích chính.

Dùng khi không có nguồn giá trực tuyến. Không điền bù, không tự đoán số liệu:
ngày hoặc giá không đọc được thì dòng đó bị loại và được báo số lượng.
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

import data_cleaner as dc
import data_loader
from sample_data import make_sample_prices

MARKET_DEFAULT = "VNINDEX"
MAX_ASSETS = 12
MIN_SESSIONS = 61  # 61 phiên giá cho 60 phiên lợi suất
_DATE_HINTS = ("ngay", "date", "dtyyyymmdd", "time", "thoi gian")
_THOUSANDS = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$")
_ISO = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}")


class PriceFileError(ValueError):
    """Tệp không đủ điều kiện làm bảng giá; thông báo viết cho người dùng."""


@dataclass
class PriceTable:
    prices: pd.DataFrame
    dropped_rows: int = 0


def _plain(text: object) -> str:
    folded = unicodedata.normalize("NFKD", str(text).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in folded if not unicodedata.combining(c)).strip().lower()


def _parse_dates(column: pd.Series) -> pd.Series:
    """Nhận ô ngày của Excel, số 20240131, chuỗi 2024-01-31 hoặc 31/01/2024."""

    if pd.api.types.is_datetime64_any_dtype(column):
        return pd.to_datetime(column, errors="coerce").dt.normalize()

    def one(value: object):
        if value is None or (not isinstance(value, str) and pd.isna(value)):
            return pd.NaT
        if isinstance(value, (int, float, np.integer, np.floating)):
            number = int(value)
            if number != value or not 19000101 <= number <= 21001231:
                return pd.NaT
            return pd.to_datetime(str(number), format="%Y%m%d", errors="coerce")
        if isinstance(value, str):
            text = value.strip()
            if re.fullmatch(r"\d{8}", text):
                return pd.to_datetime(text, format="%Y%m%d", errors="coerce")
            if _ISO.match(text):
                return pd.to_datetime(text[:10], format="%Y-%m-%d", errors="coerce")
            return pd.to_datetime(text, dayfirst=True, format="mixed", errors="coerce")
        return pd.to_datetime(value, errors="coerce")

    return pd.to_datetime(column.map(one), errors="coerce").dt.normalize()


def _parse_numbers(column: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(column):
        return pd.to_numeric(column, errors="coerce")

    def one(value: object):
        if isinstance(value, str):
            text = value.strip().replace(" ", "")
            if _THOUSANDS.match(text):
                text = text.replace(",", "")
            return text
        return value

    return pd.to_numeric(column.map(one), errors="coerce")


def to_price_table(raw: pd.DataFrame) -> PriceTable:
    """Chuyển bảng thô thành bảng giá: chỉ số là ngày, mỗi cột là một mã."""

    if raw is None or raw.empty or raw.shape[1] < 2:
        raise PriceFileError("Tệp cần một cột ngày và ít nhất một cột giá.")

    names = list(raw.columns)
    date_col = next(
        (c for c in names if any(_plain(c).startswith(h) for h in _DATE_HINTS)), names[0]
    )
    dates = _parse_dates(raw[date_col])
    if dates.notna().sum() < max(2, int(len(raw) * 0.8)):
        raise PriceFileError(
            "Không đọc được cột ngày. Đặt tên cột là Ngày và ghi dạng 31/01/2024 hoặc 2024-01-31."
        )

    columns: dict[str, pd.Series] = {}
    for col in names:
        if col == date_col:
            continue
        numbers = _parse_numbers(raw[col])
        if numbers.notna().sum() < max(2, int(len(raw) * 0.5)):
            continue
        symbol = str(col).strip().upper()
        if not symbol or symbol.startswith("UNNAMED") or symbol in columns:
            if symbol in columns:
                raise PriceFileError(f"Tệp có hai cột cùng tên {symbol}.")
            continue
        columns[symbol] = numbers.where(np.isfinite(numbers) & numbers.gt(0))
    if not columns:
        raise PriceFileError("Không tìm thấy cột giá dạng số dương.")

    frame = pd.DataFrame(columns)
    frame.index = pd.DatetimeIndex(dates)
    frame = frame[frame.index.notna()]
    if frame.index.duplicated().any():
        raise PriceFileError("Tệp có ngày bị lặp. Mỗi ngày chỉ được một dòng.")
    frame = frame.sort_index()
    frame.index.name = None
    return PriceTable(frame, dropped_rows=len(raw) - len(frame))


def select_prices(table: pd.DataFrame, assets: list[str], market: str,
                  *, divide_assets_by_1000: bool, file_name: str) -> pd.DataFrame:
    """Lấy các cột đã chọn, bỏ phiên thiếu giá và gắn nhãn nguồn là tệp tải lên."""

    assets = [a for a in dict.fromkeys(assets) if a != market]
    if market not in table.columns:
        raise PriceFileError("Chọn cột chỉ số thị trường.")
    if not assets:
        raise PriceFileError("Chọn ít nhất một mã cổ phiếu khác cột chỉ số.")
    if len(assets) > MAX_ASSETS:
        raise PriceFileError(f"Chọn tối đa {MAX_ASSETS} mã mỗi lần.")
    chosen = table.loc[:, assets + [market]].dropna(how="any").copy()
    if len(chosen) < MIN_SESSIONS:
        raise PriceFileError(
            f"Chỉ có {len(chosen)} phiên đủ giá cho các mã đã chọn; cần ít nhất {MIN_SESSIONS} phiên."
        )
    if divide_assets_by_1000:
        chosen[assets] = chosen[assets] / 1000.0
    chosen.attrs["fetch_report"] = {
        "source": f"Tệp bạn tải lên: {file_name} (chưa được kiểm chứng với sàn)",
        "user_file": True,
    }
    chosen.attrs["data_kind"] = "user_file"
    return chosen


def template_csv() -> bytes:
    """Tệp mẫu bằng dữ liệu tổng hợp, để người dùng thấy đúng bố cục."""

    frame = make_sample_prices().round(2)
    frame.insert(0, "Ngày", frame.index.strftime("%d/%m/%Y"))
    return frame.to_csv(index=False).encode("utf-8-sig")


def _read_table(payload: bytes, name: str, sheet) -> PriceTable:
    def buffer():
        stream = io.BytesIO(payload)
        stream.name = name
        return stream

    raw = dc.read_raw(buffer(), sheet=sheet, header=0)
    if isinstance(raw, dict):
        raw = next(iter(raw.values()))
    try:
        return to_price_table(raw)
    except PriceFileError as first_error:
        # Bố cục nhiều khối "Mã - Ngày - Giá" nằm cạnh nhau.
        tidy, _report = dc.extract_price_blocks(raw)
        if tidy is None:
            raise first_error
        return to_price_table(tidy)


def render_file_source() -> pd.DataFrame | None:
    """Vẽ khung tải tệp; trả bảng giá đã chọn đúng ở lượt người dùng bấm nút."""

    live_off = getattr(data_loader, "Quote", None) is None
    with st.expander("📂 Phân tích từ tệp của bạn (CSV/Excel)", expanded=live_off):
        st.caption(
            ("Nguồn giá trực tuyến đang tạm tắt. " if live_off else "") +
            "Tệp cần một cột Ngày, một cột chỉ số thị trường "
            f"và mỗi mã một cột giá đóng cửa, ít nhất {MIN_SESSIONS} phiên."
        )
        st.download_button(
            "Tải tệp mẫu (số liệu minh họa, không phải giá thật)", template_csv(),
            file_name="mau_bang_gia.csv", mime="text/csv", key="price_file_template",
        )
        uploaded = st.file_uploader("Chọn tệp bảng giá", type=["csv", "xlsx", "xls"], key="price_file")
        if uploaded is None:
            return None
        payload, name = uploaded.getvalue(), uploaded.name
        try:
            probe = io.BytesIO(payload)
            probe.name = name
            sheets = dc.list_sheets(probe)
            sheet = st.selectbox("Trang tính", sheets, key="price_file_sheet") if len(sheets) > 1 else None
            table = _read_table(payload, name, sheet)
        except Exception as exc:  # tệp người dùng: báo rõ, không làm sập trang
            st.warning(f"Chưa đọc được tệp: {exc}")
            return None

        symbols = list(table.prices.columns)
        if len(symbols) < 2:
            st.warning("Cần ít nhất hai cột giá: một chỉ số thị trường và một mã cổ phiếu.")
            return None
        if table.dropped_rows:
            st.caption(f"Đã loại {table.dropped_rows} dòng không đọc được ngày.")
        market = st.selectbox(
            "Cột chỉ số thị trường", symbols,
            index=symbols.index(MARKET_DEFAULT) if MARKET_DEFAULT in symbols else len(symbols) - 1,
            key="price_file_market",
        )
        others = [s for s in symbols if s != market]
        assets = st.multiselect("Mã cổ phiếu cần phân tích", others, default=others[:4],
                                key="price_file_assets")
        looks_like_dong = bool(assets) and float(table.prices[assets].median().median()) >= 1000
        divide = st.checkbox(
            "Giá cổ phiếu trong tệp tính bằng đồng (đổi sang nghìn đồng)",
            value=looks_like_dong, key="price_file_divide",
        )
        if not st.button("Phân tích tệp này", type="primary", key="price_file_run"):
            return None
        try:
            return select_prices(table.prices, assets, market,
                                 divide_assets_by_1000=divide, file_name=name)
        except PriceFileError as exc:
            st.warning(str(exc))
            return None
