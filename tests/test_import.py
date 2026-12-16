from pathlib import Path

import who_pays_back


def test_package_is_imported_from_this_checkout():
    source = Path(__file__).resolve().parents[1] / "src" / "who_pays_back"
    assert Path(who_pays_back.__file__).resolve().parent == source


def test_riskcore_shared_interfaces_are_importable():
    from riskcore.models import RiskModel
    from riskcore.report import Scorecard

    assert RiskModel.__module__ == "riskcore.models"
    assert Scorecard.__module__ == "riskcore.report"
