import json

import pytest

from who_pays_back.app_data import load_result


def test_missing_and_wrong_version_are_refused(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_result(tmp_path / "none.json")
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"schema": "credit_result/0"}))
    with pytest.raises(ValueError):
        load_result(path)
