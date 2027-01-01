"""python pipelines/run.py --demo   (synthetic)
python pipelines/run.py --config data/raw/config.json   (founder's approved files)
python pipelines/run.py --sba ../open-data/raw   (SBA 7(a) loans, public domain)
"""
import argparse
import sys
from pathlib import Path

from who_pays_back.logistic import FitError
from who_pays_back.outputs import build, build_sba

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--config")
    mode.add_argument("--sba", metavar="FOLDER", help="folder holding the two SBA 7(a) files")
    args = parser.parse_args()
    try:
        print(build_sba(ROOT, args.sba) if args.sba else build(ROOT, args.config))
    except (FileNotFoundError, ValueError, FitError) as error:  # PublicationBlocked included
        sys.exit(str(error))
