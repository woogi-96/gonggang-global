"""화면을 실제로 눌러 보며 기획안의 데모 순서를 따라간다."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from gonggang import db

APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    at = AppTest.from_file(APP, default_timeout=20).run()
    assert not at.exception
    return at


def click(at, label):
    next(b for b in at.button if b.label == label).click()
    at.run()
    assert not at.exception
    return at


def test_empty_profile_is_rejected(app):
    click(app, "저장하고 추천 보기")
    assert "입력이 필요한 항목" in app.error[0].value


def test_demo_flow(app):
    click(app, "데모 값 채우기")
    click(app, "저장하고 추천 보기")
    names = [m.value for m in app.markdown if m.value.startswith("#### ")]
    assert names == ["#### Haru", "#### Linh", "#### Wei"]
    click(app, "30분 약속 확정")
    assert app.success[0].value == "약속을 확정했습니다."
    assert any("14:00–14:30" in m.value for m in app.markdown)
    click(app, "약속 취소")
    assert app.info[0].value == "확정된 약속이 없습니다."


def test_language_switch_keeps_input(app):
    click(app, "데모 값 채우기")
    app.radio(key="lang").set_value("en").run()
    assert not app.exception
    assert app.text_input(key="p_nickname").value == "Minji"
    assert app.multiselect(key="p_interests").value == ["kpop", "data"]
    click(app, "Save and see matches")
    assert any("Shared interests" in m.value for m in app.markdown)


def test_partner_can_see_the_meeting(app):
    click(app, "데모 값 채우기")
    click(app, "저장하고 추천 보기")
    click(app, "30분 약속 확정")
    haru_id = 1  # 샘플 학생 중 첫 번째
    app.selectbox(key="viewer").set_value(haru_id).run()
    assert not app.exception
    assert any("Minji" in m.value for m in app.markdown if m.value.startswith("####"))
