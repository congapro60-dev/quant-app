from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_overview_has_class_race_card_and_does_not_open_by_default():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert at.button(key="overview_race").label == "Mở Cuộc đua lớp học"
    assert "race_open" not in at.session_state


def test_class_race_workspace_has_plan_and_vietstock_link():
    at = AppTest.from_string(
        "import streamlit as st; st.session_state['race_open']=True; st.session_state['race_enabled']=True; "
        "st.session_state['self_profile']={'kind':'student'}; "
        "from firebase_classroom import ClassroomSession; st.session_state['self_session']=ClassroomSession('uid-student','it','rt',9e9); "
        "from workspace_ui import render_overview; render_overview()",
        default_timeout=30,
    ).run()
    assert not at.exception
    assert any(b.label == "Lập kế hoạch trước giao dịch" for b in at.button)
    links = {link.label: link.url for link in at.get("link_button")}
    assert links["Mở Vietstock"] == "https://dautruong.vietstock.vn/giao-dich"
    assert links["Xem bảng xếp hạng Vietstock"] == "https://dautruong.vietstock.vn/xep-hang"


def test_class_race_rejects_profile_without_authenticated_session():
    at = AppTest.from_string(
        "import streamlit as st; st.session_state['race_enabled']=True; "
        "st.session_state['self_profile']={'kind':'student'}; "
        "from class_race_ui import render_class_race; render_class_race()",
        default_timeout=30,
    ).run()
    assert not at.exception
    assert not any(b.label == "Lập kế hoạch trước giao dịch" for b in at.button)
    assert any("Phiên đăng nhập chưa sẵn sàng" in w.value for w in at.warning)
