"""Bounded localStorage persistence for the classroom-race pilot."""
from __future__ import annotations

import json
import math
import os
import re
from typing import Any

import streamlit.components.v1 as components

import class_race as cr

STORAGE_KEY = "quantapp.race.v1"
_OWNER_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_component = components.declare_component(
    "qa_race_store", path=os.path.join(os.path.dirname(__file__), "components", "qa_race_store")
)


def _clean(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    try:
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > cr.MAX_IMPORT_BYTES:
            return None
        plan = value.get("plan")
        result = value.get("result")
        clean: dict[str, Any] = {}
        if isinstance(plan, dict):
            clean["plan"] = cr.decode(cr.encode(plan))
        if isinstance(result, dict):
            clean["result"] = cr.decode(cr.encode(result))
        grades = value.get("grades")
        if isinstance(grades, dict):
            clean["grades"] = {
                str(key): {str(k): _grade_number(v) for k, v in row.items()}
                for key, row in grades.items() if isinstance(row, dict)
            }
        if len(json.dumps(clean, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) > cr.MAX_IMPORT_BYTES:
            return None
        return clean if clean else None
    except (TypeError, ValueError, OverflowError, cr.RaceRecordError):
        return None


def _grade_number(value: Any) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Điểm không hữu hạn.")
    return number


def _owner_id(state: dict[str, Any]) -> str | None:
    """Return the authenticated Firebase UID used to namespace localStorage.

    Race records are classroom data, not anonymous app preferences.  Refuse to
    persist or restore when the account marker is missing/invalid so a shared
    browser cannot accidentally expose one learner's records to another.
    """
    session = state.get("self_session")
    uid = getattr(session, "uid", None)
    if isinstance(uid, str) and _OWNER_RE.fullmatch(uid):
        return uid
    return None


def restore(state: dict[str, Any]) -> bool:
    owner = _owner_id(state)
    if owner is None:
        return False
    if state.get("_race_restored") and state.get("_race_owner") == owner:
        return False
    # A Streamlit session can survive logout/login. Never carry the previous
    # account's race data into the newly authenticated account.
    if state.get("_race_owner") not in (None, owner):
        for key in ("class_race_plan", "class_race_result", "race_grades"):
            state.pop(key, None)
        state.pop("_race_restored", None)
    state["_race_owner"] = owner
    try:
        value = _component(mode="restore", payload=None, owner=owner, key="qa_race_restore")
    except Exception:
        return False
    clean = _clean(value)
    if clean is None:
        return False
    state["_race_restored"] = True
    state["_race_owner"] = owner
    state.update({
        "class_race_plan": clean.get("plan"),
        "class_race_result": clean.get("result"),
        "race_grades": clean.get("grades", {}),
    })
    return True


def persist(state: dict[str, Any]) -> bool:
    owner = _owner_id(state)
    if owner is None:
        return False
    if state.get("_race_owner") not in (None, owner):
        return False
    payload = {
        "plan": state.get("class_race_plan"),
        "result": state.get("class_race_result"),
        "grades": state.get("race_grades"),
    }
    if not payload["plan"] and not payload["result"] and not payload["grades"]:
        return False
    clean = _clean(payload)
    if clean is None:
        return False
    try:
        _component(mode="save", payload=clean, owner=owner, key="qa_race_save")
    except Exception:
        return False
    return True
