"""python web/export_web.py outputs/demo/result.json web_out.json"""
import json
import sys
from pathlib import Path

from who_pays_back.export import export_scene
from who_pays_back.outputs import _commit

if __name__ == "__main__":
    result = json.loads(Path(sys.argv[1]).read_text())
    print(export_scene(result, sys.argv[2], _commit()))
