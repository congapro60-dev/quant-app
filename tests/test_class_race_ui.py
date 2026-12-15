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
        "import streamlit as st; st.session_state['race_open']=True; "
        "from workspace_ui import render_overview; render_overview()",
        default_timeout=30,
    ).run()
    assert not at.exception
    assert any(b.label == "Lập kế hoạch trước giao dịch" for b in at.button)
    assert any("dautruong.vietstock.vn" in (link.url or "") for link in at.get("link_button"))
