"""The app reads one run's result.json and nothing else; it holds no raw rows."""
import json
from pathlib import Path

from who_pays_back.run import RESULT_SCHEMA


def is_synthetic(result: dict) -> bool:
    """Only an explicit True counts; anything else is treated as private."""
    return result.get("synthetic") is True


def load_result(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"no run found at {path}; run python pipelines/run.py --demo")
    result = json.loads(path.read_text())
    if result.get("schema") != RESULT_SCHEMA:
        raise ValueError(f"unsupported result version: {result.get('schema')}")
    return result
