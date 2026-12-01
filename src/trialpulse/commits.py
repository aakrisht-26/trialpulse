"""Commit IDs from before the history rewrite of 2026-11-30 (ADR 0086).

The rewrite gave every commit of main a new ID. Each commit keeps its tree, its dates and
its message apart from two removed trailers, and the annotated tag prereg-v1 was re-created,
with its tagger, date and message, on the new registration commit. The result files of the
locked run, the MLflow runs and the documents written before that day name the old IDs.

config/commit_map.tsv maps each old commit ID, and the old tag object, to the new one. The
tools that check a recorded commit against the current history (eval.results and
explain.report) translate it here first, and the documents they and eval.results_dev write
cite a rewritten ID as `old` (now `new`), so that a reader can use either.
"""

import csv
from functools import cache
from pathlib import Path

from trialpulse.config import REPO_ROOT

MAP_PATH = REPO_ROOT / "config" / "commit_map.tsv"
HEADER = ["kind", "before", "after"]
KINDS = frozenset({"commit", "tag"})
_HEX = frozenset("0123456789abcdef")


def _object_id(value: str, where: str) -> str:
    if len(value) != 40 or not set(value) <= _HEX:
        raise ValueError(f"{where}: {value!r} is not a full object ID")
    return value


@cache
def rewritten(path: Path = MAP_PATH) -> dict[str, str]:
    """Every object of the rewrite, from its old full ID to its new one."""
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh, delimiter="\t"))
    if not rows or rows[0] != HEADER:
        raise ValueError(f"{path}: the header must be {HEADER}")
    mapping: dict[str, str] = {}
    for number, row in enumerate(rows[1:], start=2):
        where = f"{path}:{number}"
        if len(row) != len(HEADER) or row[0] not in KINDS:
            raise ValueError(f"{where}: expected a kind in {sorted(KINDS)} and two object IDs")
        before, after = _object_id(row[1], where), _object_id(row[2], where)
        if before in mapping:
            raise ValueError(f"{where}: {before[:12]} is mapped twice")
        mapping[before] = after
    afters = set(mapping.values())
    if len(afters) != len(mapping):
        raise ValueError(f"{path}: two old IDs map to the same new ID")
    if afters & mapping.keys():
        raise ValueError(f"{path}: an ID is both an old and a new one")
    return mapping


@cache
def _original(path: Path = MAP_PATH) -> dict[str, str]:
    return {after: before for before, after in rewritten(path).items()}


def current(object_id: str, path: Path = MAP_PATH) -> str:
    """The ID of the same object in the current history: the new ID of a rewritten object,
    otherwise the ID itself."""
    return rewritten(path).get(object_id, object_id)


def cite(object_id: str, length: int, path: Path = MAP_PATH) -> str:
    """How a document cites an ID, shortened to `length` characters: `old` (now `new`) for
    an object of the rewrite, whichever of its two IDs is given, and `id` for any other."""
    before = _original(path).get(object_id, object_id)
    after = rewritten(path).get(before)
    if after is None:
        return f"`{object_id[:length]}`"
    return f"`{before[:length]}` (now `{after[:length]}`)"
