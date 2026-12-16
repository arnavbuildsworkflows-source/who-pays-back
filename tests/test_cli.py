import runpy
import sys
from pathlib import Path

import pytest

from who_pays_back import outputs
from who_pays_back.logistic import FitError

SCRIPT = str(Path(__file__).parents[1] / "pipelines" / "run.py")


@pytest.mark.parametrize("error", [ValueError("validation cohort needs both outcomes"),
                                   FitError("training data needs both outcomes")])
def test_one_class_cohorts_exit_with_the_message(monkeypatch, error):
    def fail(*args):
        raise error

    monkeypatch.setattr(outputs, "build", fail)
    monkeypatch.setattr(sys, "argv", ["run.py", "--demo"])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(SCRIPT, run_name="__main__")
    assert stopped.value.code == str(error)
