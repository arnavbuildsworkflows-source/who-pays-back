from pathlib import Path

import who_pays_back


def test_package_is_imported_from_this_checkout():
    source = Path(__file__).resolve().parents[1] / "src" / "who_pays_back"
    assert Path(who_pays_back.__file__).resolve().parent == source
