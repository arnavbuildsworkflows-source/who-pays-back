import pytest

from who_pays_back.release import check

README = "intro\nthe headline\n"


def test_synthetic_runs_pass_only_as_a_dry_run():
    result = {"synthetic": True, "headline": "the headline"}
    check(result, README, dry_run=True)
    with pytest.raises(RuntimeError, match="synthetic"):
        check(result, README, dry_run=False)


def test_headline_must_match_the_readme():
    with pytest.raises(RuntimeError, match="README"):
        check({"synthetic": False, "headline": "other"}, README, dry_run=False)
