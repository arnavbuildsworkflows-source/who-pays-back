import pytest

from who_pays_back import release

README = "intro\nthe headline\n"
SYNTHETIC = {"synthetic": True, "headline": "the headline"}
REAL = {"synthetic": False, "headline": "the headline"}


def test_synthetic_runs_pass_only_as_a_dry_run():
    release.check(SYNTHETIC, README, dry_run=True)
    with pytest.raises(RuntimeError, match="synthetic"):
        release.check(SYNTHETIC, README, dry_run=False)


@pytest.mark.parametrize("dry_run", [True, False])
def test_real_results_are_refused_without_founder_clearance(dry_run, monkeypatch):
    monkeypatch.setenv("REAL_PUBLICATION_CLEARED", "1")  # no environment shortcut
    assert release.REAL_PUBLICATION_CLEARED is False
    with pytest.raises(RuntimeError, match="not cleared"):
        release.check(REAL, README, dry_run=dry_run)


def test_headline_must_match_the_readme():
    with pytest.raises(RuntimeError, match="README"):
        release.check({"synthetic": True, "headline": "other"}, README, dry_run=True)
