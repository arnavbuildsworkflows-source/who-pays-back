"""python pipelines/preflight.py --config data/raw/config.json   (reads only)"""
import argparse
import sys

from who_pays_back.preflight import preflight

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    problems = preflight(parser.parse_args().config)
    for problem in problems:
        print(f"- {problem}")
    if problems:
        sys.exit(f"{len(problems)} problem(s); fix them before running the pipeline")
    print("preflight passed: files, columns and periods are usable")
