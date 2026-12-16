from pathlib import Path

from streamlit.testing.v1 import AppTest

from who_pays_back.run import run_demo

APP = str(Path(__file__).parents[1] / "app" / "streamlit_app.py")


def test_app_shows_buckets_and_both_models(tmp_path, monkeypatch):
    run_demo(tmp_path, per_year=1500)
    monkeypatch.setenv("WHO_PAYS_BACK_RESULT", str(tmp_path / "result.json"))
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception
    assert "SYNTHETIC" in app.warning[0].value
    caption = app.caption[0].value
    assert "24-month" in caption and "LGD 35%" in caption and "original balance" in caption
    assert len(app.dataframe[0].value) == 10
    assert app.dataframe[1].value.index.tolist() == ["logistic", "tree"]


def test_app_explains_a_missing_run(tmp_path, monkeypatch):
    monkeypatch.setenv("WHO_PAYS_BACK_RESULT", str(tmp_path / "none.json"))
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and "pipelines/run.py" in app.error[0].value


def test_app_default_definition_matches_the_labels(tmp_path, monkeypatch):
    run_demo(tmp_path, per_year=1500)
    monkeypatch.setenv("WHO_PAYS_BACK_RESULT", str(tmp_path / "result.json"))
    caption = AppTest.from_file(APP, default_timeout=60).run().caption[0].value
    for phrase in ("90+ days past due", "RA", "02", "03", "09", "24 months"):
        assert phrase in caption
