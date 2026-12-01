"""The map of the history rewrite of 2026-11-30 (ADR 0086)."""

import re
import subprocess
from pathlib import Path

import pytest

from trialpulse import commits
from trialpulse.config import REPO_ROOT

REGISTRATION = (
    "2ee8498a2fce6ffeceb486f679310a9cecab7005",
    "9b3ea16d49bdddb4035a74f248e875769782a733",
)
RECORD = (
    "4991ea5d82b546b768de9de2b09cdc8d848c3073",
    "7762415daac264925ceb6c05f0840de5190171f7",
)
TAG = (
    "b2af9c072fd1adeb43f266962684c02b66ab5f32",
    "7dcee6dd11f1205bbc961806384fd50e48aaaada",
)
A, B, C = "a" * 40, "b" * 40, "c" * 40


def test_the_map_holds_every_commit_of_the_rewrite_and_the_tag_object() -> None:
    mapping = commits.rewritten()
    assert len(mapping) == 517  # 516 commits and the tag object of prereg-v1
    for before, after in (REGISTRATION, RECORD, TAG):
        assert mapping[before] == after


def test_an_id_is_translated_and_cited_as_old_now_new() -> None:
    before, after = REGISTRATION
    assert commits.current(before) == after
    assert commits.current(after) == after
    assert commits.current(A) == A
    cited = "`2ee8498a2fce` (now `9b3ea16d49bd`)"
    assert commits.cite(before, 12) == cited
    assert commits.cite(after, 12) == cited  # either ID of the pair cites the pair
    assert commits.cite(TAG[0], 7) == "`b2af9c0` (now `7dcee6d`)"
    assert commits.cite(A, 7) == "`aaaaaaa`"


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([["kind", "old", "new"]], "the header"),
        ([["branch", A, B]], "expected a kind"),
        ([["commit", A]], "expected a kind"),
        ([["commit", A[:39], B]], "not a full object ID"),
        ([["commit", A, B.upper()]], "not a full object ID"),
        ([["commit", A, B], ["commit", A, C]], "mapped twice"),
        ([["commit", A, C], ["commit", B, C]], "the same new ID"),
        ([["commit", A, B], ["commit", B, C]], "both an old and a new one"),
    ],
)
def test_a_map_that_is_not_one_to_one_on_full_ids_is_refused(
    tmp_path: Path, rows: list[list[str]], message: str
) -> None:
    lines = rows if rows[0][0] == "kind" else [commits.HEADER, *rows]
    path = tmp_path / "commit_map.tsv"
    path.write_text("".join("\t".join(row) + "\n" for row in lines), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        commits.rewritten(path)


def _git(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        input=stdin, capture_output=True, text=True, encoding="utf-8", check=True,
    )  # fmt: skip
    return done.stdout


def _commit_of(name: str) -> str | None:
    done = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "rev-parse", "--verify", "-q", f"{name}^{{commit}}"],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    return done.stdout.strip() or None


def _parents(tip: str) -> dict[str, list[str]]:
    rows = [line.split() for line in _git("rev-list", "--parents", tip).splitlines()]
    return {row[0]: row[1:] for row in rows}


def test_the_map_is_the_rewrite_of_the_old_history() -> None:
    """Where the clone holds the old history (the tag archive/pre-rewrite, or the laptop's
    backup ref), the map holds exactly its commits, and each new commit has the old one's
    tree and the new IDs of its parents; the two tag objects of prereg-v1 differ only in the
    commit they point at. Skipped where the old history is not fetched."""
    tips = (_commit_of(name) for name in ("archive/pre-rewrite", "refs/backup/pre-rewrite-main"))
    old_tip = next((tip for tip in tips if tip), None)
    if old_tip is None:
        pytest.skip("this clone does not hold the history from before the rewrite")
    mapping = {old: new for old, new in commits.rewritten().items() if old != TAG[0]}
    old, new = _parents(old_tip), _parents(mapping[old_tip])
    assert old.keys() == mapping.keys()
    assert new.keys() == set(mapping.values())
    moved = [c for c, parents in old.items() if new[mapping[c]] != [mapping[p] for p in parents]]
    assert moved == []
    ids = [oid for pair in mapping.items() for oid in pair]
    found = _git(
        "cat-file", "--batch-check=%(objectname)", stdin="".join(f"{i}^{{tree}}\n" for i in ids)
    )
    trees = dict(zip(ids, found.splitlines(), strict=True))
    assert all(re.fullmatch("[0-9a-f]{40}", tree) for tree in trees.values())
    assert [c for c, n in mapping.items() if trees[c] != trees[n]] == []
    held = _git("cat-file", "--batch-check=%(objecttype)", stdin="".join(f"{t}\n" for t in TAG))
    if held.split() == ["tag", "tag"]:
        before, after = (_git("cat-file", "tag", oid) for oid in TAG)
        target = before.splitlines()[0].removeprefix("object ")
        assert after == before.replace(target, commits.current(target), 1)
