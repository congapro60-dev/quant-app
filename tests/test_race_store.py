import class_race as cr
import race_store
from types import SimpleNamespace


def _plan():
    return cr.build_plan(
        race_id="NHDTB-11", student_code="HS-7F3K", ticker="FPT",
        thesis="Kiểm tra luận điểm bằng dữ liệu.", entry_rule="Có điều kiện.",
        stop_rule="Thoát khi sai.", exit_rule="Theo kế hoạch.", source="Nguồn công khai",
        planned_entry_price=100, planned_at="2026-12-20 09:15", planned_quantity=1,
    )


def _state(uid="uid-student-1"):
    return {"self_session": SimpleNamespace(uid=uid), "class_race_plan": _plan(),
            "class_race_result": None, "race_grades": {}}


def test_race_store_persist_sends_validated_payload(monkeypatch):
    calls = []
    monkeypatch.setattr(race_store, "_component", lambda **kwargs: calls.append(kwargs))
    assert race_store.persist(_state())
    assert calls[0]["mode"] == "save"
    assert calls[0]["owner"] == "uid-student-1"
    assert calls[0]["payload"]["plan"]["race_id"] == "NHDTB-11"


def test_race_store_restore_rejects_untrusted_record(monkeypatch):
    bad = {"plan": {"kind": "race_plan", "student_code": "student_name"}}
    monkeypatch.setattr(race_store, "_component", lambda **kwargs: bad)
    state = {"self_session": SimpleNamespace(uid="uid-student-1")}
    assert race_store.restore(state) is False
    assert "class_race_plan" not in state


def test_race_store_does_not_persist_without_authenticated_owner(monkeypatch):
    calls = []
    monkeypatch.setattr(race_store, "_component", lambda **kwargs: calls.append(kwargs))
    assert race_store.persist({"class_race_plan": _plan()}) is False
    assert calls == []


def test_race_store_clears_previous_account_before_restore(monkeypatch):
    calls = []
    monkeypatch.setattr(race_store, "_component", lambda **kwargs: calls.append(kwargs) or None)
    state = {"self_session": SimpleNamespace(uid="uid-new"), "_race_owner": "uid-old",
             "_race_restored": True, "class_race_plan": _plan(),
             "class_race_result": {"stale": True}, "race_grades": {"old": {"score": 9}}}
    assert race_store.restore(state) is False
    assert "class_race_plan" not in state
    assert state["_race_owner"] == "uid-new"
    assert calls and calls[0]["owner"] == "uid-new"
