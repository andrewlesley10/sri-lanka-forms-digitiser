from pathlib import Path

import pytest

from digitiser.app import db

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not hasattr(AppTest, "file_uploader"), reason="Requires Streamlit upload test support")
def test_review_requires_approval_and_rechecks_edits(tmp_path, monkeypatch):
    monkeypatch.setenv("DIGITISER_DATA", str(tmp_path))
    app = AppTest.from_file(str(ROOT / "src/digitiser/app/main.py"), default_timeout=30).run()
    photo = (ROOT / "data/sample/images/000008.jpg").read_bytes()
    app.file_uploader[0].upload("sample.jpg", photo, "image/jpeg").run()
    assert not app.exception
    assert not db.search_records()
    inputs = {item.label: item for item in app.text_input}
    inputs["NIC number"].set_value("invalid").run()
    assert app.button[0].disabled
    app.checkbox[0].check().run()
    assert not app.button[0].disabled
    app.text_input[1].set_value("still invalid").run()
    assert app.button[0].disabled
    app.text_input[1].set_value("696977159V").run()
    app.text_input[0].set_value("ලහිරු Test").run()
    assert not app.button[0].disabled
    app.button[0].click().run()
    assert not app.exception and app.success
    assert db.search_records("ලහිරු")[0]["nic"] == "696977159V"
    assert len(db.search_records()) == 1
