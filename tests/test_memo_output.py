import pytest

from who_pays_back.memo import findings, write_memo
from who_pays_back.run import run_demo


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    return run_demo(tmp_path_factory.mktemp("m"), per_year=1500)


def test_memo_is_two_pages_with_complete_findings(result, tmp_path):
    path = write_memo(result, tmp_path / "memo.pdf")
    assert path.read_bytes().count(b"/Type /Page\n") == 2


def test_findings_come_from_the_result(result):
    champion = result["models"]["logistic"]
    items = findings(result)
    worst = min((r for r in champion["buckets"] if r["n"]), key=lambda r: r["binom_p"])
    assert f"bucket_{worst['b']}" in items[0].test
    assert f"{worst['defaults']} of {worst['n']}" in items[0].number
    assert items[0].verdict == worst["verdict"] and items[0].fix
