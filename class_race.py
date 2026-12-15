"""Local-first classroom race records.

Race records stay in the learner's browser or an explicitly exported JSON file.
They are not sent through the current Firebase aggregate-submission channel.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from typing import Any, Mapping

SCHEMA_VERSION = 1
MAX_IMPORT_BYTES = 256 * 1024
MAX_TEXT = 2_000
MAX_CODE = 32
_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,31}$")
_EMAIL_RE = re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+(?![\w.-])")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)")
_LONG_DIGITS_RE = re.compile(r"(?<!\d)\d{9,16}(?!\d)")
_API_RE = re.compile(r"(?i)(?:sk-[A-Za-z0-9_-]{16,}|AIza[A-Za-z0-9_-]{20,}|bearer\s+[A-Za-z0-9._-]{16,})")

PLAN_KEYS = {
    "version", "kind", "race_id", "student_code", "ticker", "thesis",
    "entry_rule", "stop_rule", "exit_rule", "source", "created_at",
    "planned_entry_price", "planned_at", "planned_quantity", "price_unit",
}
RESULT_KEYS = PLAN_KEYS | {
    "entry_price", "exit_price", "quantity", "result_note", "reflection", "finished_at",
    "actual_entry_at", "actual_exit_at", "data_source",
}


class RaceRecordError(ValueError):
    """Record is malformed, oversized, or contains unsafe text."""


def _text(value: Any, field: str, limit: int = MAX_TEXT, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise RaceRecordError(f"{field} phải là văn bản.")
    if required and not value.strip():
        raise RaceRecordError(f"{field} không được để trống.")
    if len(value) > limit or any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise RaceRecordError(f"{field} quá dài hoặc chứa ký tự không hợp lệ.")
    if _EMAIL_RE.search(value) or _PHONE_RE.search(value) or _LONG_DIGITS_RE.search(value):
        raise RaceRecordError("Không đưa email, số điện thoại hoặc mã định danh vào phiếu.")
    if _API_RE.search(value):
        raise RaceRecordError("Không đưa khóa API hoặc token vào phiếu.")
    return value.strip()


def _code(value: Any, field: str = "student_code") -> str:
    text = _text(value, field, MAX_CODE)
    if not _CODE_RE.fullmatch(text):
        raise RaceRecordError(f"{field} chỉ dùng mã ẩn danh 3–32 ký tự.")
    return text


def _number(value: Any, field: str, *, minimum: float = 0.0, integer: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RaceRecordError(f"{field} phải là số.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise RaceRecordError(f"{field} không hợp lệ.") from exc
    if not math.isfinite(number) or number < minimum:
        raise RaceRecordError(f"{field} không hợp lệ.")
    if integer and not number.is_integer():
        raise RaceRecordError(f"{field} phải là số nguyên.")
    return int(number) if number.is_integer() else number


def _timestamp(value: Any, field: str) -> str:
    return _text(value, field, 64)


def _validate(payload: Mapping[str, Any], *, result: bool) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise RaceRecordError("Phiếu phải là một đối tượng JSON.")
    keys = RESULT_KEYS if result else PLAN_KEYS
    if set(payload) != keys:
        raise RaceRecordError("Phiếu không đúng cấu trúc.")
    if payload["version"] != SCHEMA_VERSION or payload["kind"] != ("race_result" if result else "race_plan"):
        raise RaceRecordError("Phiên bản hoặc loại phiếu không được hỗ trợ.")
    clean = {
        "version": SCHEMA_VERSION,
        "kind": payload["kind"],
        "race_id": _code(payload["race_id"], "race_id"),
        "student_code": _code(payload["student_code"]),
        "ticker": _text(payload["ticker"], "mã cổ phiếu", 16),
        "thesis": _text(payload["thesis"], "luận điểm"),
        "entry_rule": _text(payload["entry_rule"], "điều kiện vào lệnh"),
        "stop_rule": _text(payload["stop_rule"], "điểm vô hiệu/giới hạn lỗ"),
        "exit_rule": _text(payload["exit_rule"], "điều kiện thoát lệnh"),
        "source": _text(payload["source"], "nguồn tham khảo", required=False),
        "created_at": _timestamp(payload["created_at"], "thời điểm lập kế hoạch"),
        "planned_entry_price": _number(payload["planned_entry_price"], "giá dự kiến", minimum=0.000001),
        "planned_at": _timestamp(payload["planned_at"], "thời điểm dự kiến"),
        "planned_quantity": _number(payload["planned_quantity"], "khối lượng dự kiến", minimum=1, integer=True),
        "price_unit": _text(payload["price_unit"], "đơn vị giá", 64),
    }
    if result:
        clean.update({
            "entry_price": _number(payload["entry_price"], "giá vào mô phỏng", minimum=0.000001),
            "exit_price": _number(payload["exit_price"], "giá thoát mô phỏng", minimum=0.000001),
            "quantity": _number(payload["quantity"], "khối lượng", minimum=1, integer=True),
            "result_note": _text(payload["result_note"], "kết quả", required=False),
            "reflection": _text(payload["reflection"], "phản tư", required=False),
            "finished_at": _timestamp(payload["finished_at"], "thời điểm kết thúc"),
            "actual_entry_at": _timestamp(payload["actual_entry_at"], "thời điểm khớp vào mô phỏng"),
            "actual_exit_at": _timestamp(payload["actual_exit_at"], "thời điểm khớp thoát mô phỏng"),
            "data_source": _text(payload["data_source"], "nguồn kết quả", 200),
        })
    return clean


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def build_plan(*, race_id: str, student_code: str, ticker: str, thesis: str,
               entry_rule: str, stop_rule: str, exit_rule: str, source: str,
               planned_entry_price: float, planned_at: str, planned_quantity: int,
               price_unit: str = "Nghìn VND/cổ phiếu") -> dict[str, Any]:
    return _validate({
        "version": SCHEMA_VERSION, "kind": "race_plan", "race_id": race_id,
        "student_code": student_code, "ticker": ticker, "thesis": thesis,
        "entry_rule": entry_rule, "stop_rule": stop_rule, "exit_rule": exit_rule,
        "source": source, "created_at": _now(), "planned_entry_price": planned_entry_price,
        "planned_at": planned_at, "planned_quantity": planned_quantity, "price_unit": price_unit,
    }, result=False)


def build_result(plan: Mapping[str, Any], *, entry_price: float, exit_price: float,
                 quantity: int, actual_entry_at: str, actual_exit_at: str,
                 data_source: str, result_note: str = "", reflection: str = "") -> dict[str, Any]:
    clean_plan = _validate(plan, result=False)
    return _validate({**clean_plan, "kind": "race_result", "entry_price": entry_price,
                      "exit_price": exit_price, "quantity": quantity,
                      "result_note": result_note, "reflection": reflection,
                      "finished_at": _now(), "actual_entry_at": actual_entry_at,
                      "actual_exit_at": actual_exit_at, "data_source": data_source}, result=True)


def encode(record: Mapping[str, Any]) -> bytes:
    if not isinstance(record, Mapping):
        raise RaceRecordError("Phiếu phải là một đối tượng JSON.")
    clean = _validate(record, result=record.get("kind") == "race_result")
    raw = json.dumps(clean, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_IMPORT_BYTES:
        raise RaceRecordError("Phiếu quá lớn.")
    return raw


def decode(payload: bytes | str) -> dict[str, Any]:
    raw = payload if isinstance(payload, bytes) else str(payload or "").encode("utf-8")
    if not raw.strip() or len(raw) > MAX_IMPORT_BYTES:
        raise RaceRecordError("Tệp phiếu rỗng hoặc quá lớn.")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RaceRecordError("Tệp phiếu không phải JSON hợp lệ.") from exc
    return _validate(value, result=value.get("kind") == "race_result" if isinstance(value, dict) else False)


def grade(*, knowledge: float, reasoning: float, risk_control: float, reflection: float) -> dict[str, float]:
    """Use the app rubric: knowledge 30%, reasoning 30%, risk/source 25%, reflection 15%."""
    parts = {"kien_thuc": knowledge, "lap_luan": reasoning,
             "rui_ro_nguon": risk_control, "nhat_ky": reflection}
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 10 for v in parts.values()):
        raise RaceRecordError("Điểm phải nằm trong khoảng 0–10.")
    weights = {"kien_thuc": 0.30, "lap_luan": 0.30, "rui_ro_nguon": 0.25, "nhat_ky": 0.15}
    total = round(sum(parts[key] * weights[key] for key in parts) * 10, 2)
    return {**{key: round(float(value), 2) for key, value in parts.items()}, "tong": total}
