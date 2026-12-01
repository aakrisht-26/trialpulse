"""docs/results.md from the result files of the locked run (Step 11), on made-up result files.
No locked origin is evaluated: the files are written here as an unlocked run would write
them."""

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from trialpulse.cli import RefusedError
from trialpulse.commits import current
from trialpulse.config import load_project_config
from trialpulse.eval import results

COMMIT, TAG_OBJECT = "c" * 40, "t" * 40
UNLOCK = {
    "tag": "prereg-v1",
    "tag_object": TAG_OBJECT,
    "commit": COMMIT,
    "registered": "2026-11-01",
    "remote": "origin",
}


def _tracking(name: str, commit: str = COMMIT, dirty: str = "no") -> dict[str, str]:
    return {
        "run_name": name,
        "run_id": f"{abs(hash(name)):032x}"[:32],
        "git_commit": commit,
        "git_dirty": dirty,
        "store": "mlflow",
        "store_description": "the server",
        "experiment": "x",
    }


MAIN_INPUTS = {
    "landmarks": results.relative(results.LANDMARKS_PATH),
    "training_dir": results.relative(results.TRAINING_DIR),
    "features_dir": results.relative(results.FEATURES_DIR),
    "training_features_dir": results.relative(results.FEATURES_DIR),
    "predictions_dir": results.relative(results.PREDICTIONS_DIR),
    "cohort_variant": None,
}
VARIANT_INPUTS = {
    **MAIN_INPUTS,
    "landmarks": results.relative(results.VARIANT_COHORT_DIR / results.LANDMARKS_PATH.name),
    "features_dir": "data/features_unknown_as_stop",
    "predictions_dir": results.relative(results.PREDICTIONS_DIR / "unknown-as-stop"),
    "cohort_variant": "unknown-as-stop",
}


def _sha(model: str, year: str) -> str:
    return hashlib.sha256(f"{model} {year}".encode()).hexdigest()


def _scores(model: str, year: str) -> dict[str, str]:
    """A scores file as the walk-forward run of a model and origin records it."""
    return {"path": f"{model}_{year}/origin_{year}-01-01.parquet", "sha256": _sha(model, year)}


def _read_by(models: tuple[str, ...], years: tuple[str, ...]) -> list[dict[str, str]]:
    return [{"model": m, "origin": f"{y}-01-01", **_scores(m, y)} for m in models for y in years]


def _interval(value: float, half: float = 0.01) -> dict[str, float]:
    return {"estimate": value, "ci_low": value - half, "ci_high": value + half}


def _pooled(auc: float, slope: float, n: int = 50_000) -> dict[str, Any]:
    return {
        "n_rows": n,
        "auc": _interval(auc),
        "brier": _interval(0.03, 0.001),
        "lift": _interval(3.1, 0.2),
        "calibration_slope": slope,
        "calibration_intercept": 0.05,
        "single_censoring_curve": {
            "auc": auc - 0.005,
            "brier": 0.0302,
            "lift": 3.05,
            "calibration_slope": slope + 0.01,
            "calibration_intercept": 0.04,
        },
        "calibration_table": [
            {"bin": b, "n": n // 10, "mean_predicted": 0.004 * b, "observed_cif": 0.0038 * b}
            for b in range(1, 11)
        ],
    }


def _walkforward(model: str, year: str, auc: float, slope: float, **extra: Any) -> dict[str, Any]:
    by_index = {str(k): _pooled(auc - 0.01 * k, slope, 5000) for k in range(7)}
    horizons = {
        m: {
            "pooled": _pooled(
                auc - (0.015 if m == "24" else 0), slope - (0.04 if m == "24" else 0)
            ),
            "by_landmark_index": by_index,
        }
        for m in ("12", "24")
    }
    variant = extra.get("variant") == "unknown-as-stop"
    return {
        "model": model,
        "origins_spec": year,
        "bootstrap_resamples": 1000,
        "unlock": UNLOCK,
        "origins": [
            {
                "origin": f"{year}-01-01",
                "role": "stress" if year == "2020" else "test",
                "predictions": _scores(model, f"{year} variant" if variant else year),
                "horizons": horizons,
            }
        ],
        "inputs": VARIANT_INPUTS if variant else MAIN_INPUTS,
        "tracking": _tracking(f"{model}-{year}"),
        **extra,
    }


def _write(path: Path, content: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")


PREDICTIONS = [
    {
        "id": "h1_delta_auc_12",
        "statement": "M4 minus M1, landmark 0, 12 months",
        "predicted": 0.007,
        "low": -0.02,
        "high": 0.02,
    },
    {
        "id": "h1_delta_auc_24",
        "statement": "M4 minus M1, landmark 0, 24 months",
        "predicted": 0.009,
        "low": 0.0,
        "high": 0.03,
        "low_exclusive": True,
    },
    {
        "id": "h2_slope_12",
        "statement": "slope of M3 minus M2 per landmark index",
        "predicted": 0.005,
        "low": 0.0,
        "high": 0.012,
        "low_exclusive": True,
    },
    {
        "id": "h3_difference_12",
        "statement": "operational minus scientific AUC",
        "predicted": 0.07,
        "low": 0.02,
        "high": 0.13,
    },
    {
        "id": "h5_difference",
        "statement": "2020 minus 2018 and 2019",
        "predicted": -0.025,
        "low": -0.08,
        "high": -0.005,
    },
    {
        "id": "auc_12_2018",
        "statement": "champion AUC, 12 months, 2018",
        "predicted": 0.725,
        "low": 0.7,
        "high": 0.75,
    },
    {
        "id": "auc_12_2019",
        "statement": "champion AUC, 12 months, 2019",
        "predicted": 0.725,
        "low": 0.7,
        "high": 0.75,
    },
    {
        "id": "brier_12_2019",
        "statement": "champion Brier, 12 months, 2019",
        "predicted": 0.031,
        "low": 0.024,
        "high": 0.038,
    },
]


def _registration(predictions: list[dict[str, Any]] | None = None) -> str:
    block = json.dumps({"predictions": PREDICTIONS if predictions is None else predictions})
    return f"# Pre-registration\n\nRegistered: 2026-11-01\n\n```json predictions\n{block}\n```\n"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A complete locked run. The 2019 AUC (0.755) is outside its registered range, and the
    2018 calibration slope at 24 months (0.78) breaks H4."""
    base = tmp_path / "results"
    aucs = {"m0": 0.55, "m1": 0.70, "m2": 0.66, "m3": 0.70, "m4": 0.73}
    for model, auc in aucs.items():
        for year in ("2018", "2019"):
            value = 0.755 if (model, year) == ("m4", "2019") else auc
            _write(
                base / "walkforward" / f"{model}_{year}.json",
                _walkforward(model, year, value, 0.82 if year == "2018" else 0.9),
            )
    _write(base / "walkforward" / "m4_2020.json", _walkforward("m4", "2020", 0.70, 0.85))
    for year in ("2018", "2019"):
        _write(
            base / "walkforward" / "unknown-as-stop" / f"m4_{year}.json",
            _walkforward("m4", year, 0.71, 0.8, variant="unknown-as-stop"),
        )
    pair = {
        "model": "m4",
        "baseline": "m1",
        "horizons": {
            m: {"0": {"delta_auc": _interval(d)}} for m, d in (("12", 0.004), ("24", 0.012))
        },
    }
    pair["inputs"] = _read_by(("m4", "m1"), ("2018", "2019"))
    common = {
        "unlock": UNLOCK,
        "bootstrap_resamples": 1000,
        "predictions_dir": results.relative(results.PREDICTIONS_DIR),
    }
    _write(
        base / "compare" / "test" / "m4__m1.json",
        {"pairs": [pair], **common, "tracking": _tracking("compare-m4-vs-m1-test")},
    )
    trend = {
        m: {"slope": _interval(0.006, 0.003), "late_minus_early": _interval(0.02)}
        for m in ("12", "24")
    }
    pair = {
        "model": "m3",
        "baseline": "m2",
        "trend": trend,
        "horizons": {
            m: {"all": {"delta_auc": _interval(0.04)}, "0": {"delta_auc": _interval(0.02)}}
            for m in ("12", "24")
        },
    }
    pair["inputs"] = _read_by(("m3", "m2"), ("2018", "2019"))
    _write(
        base / "compare" / "test" / "m3__m2.json",
        {"pairs": [pair], **common, "tracking": _tracking("compare-m3-vs-m2-test")},
    )
    by_origin = {
        f"{y}-01-01": {
            "cases": {"operational": 1800, "scientific": 210, "other": 400, "none": 300},
            "operational": 0.74,
            "scientific": 0.67,
            "intervals": {
                "operational": _interval(0.74),
                "scientific": _interval(0.67),
                "difference": _interval(0.07, 0.05),
            },
        }
        for y in ("2018", "2019")
    }
    _write(
        base / "hypotheses" / "h3-test.json",
        {
            "horizons": {
                m: {
                    "operational": _interval(0.74),
                    "scientific": _interval(0.67),
                    "difference": _interval(0.07 - (0.01 if m == "24" else 0), 0.04),
                    "by_origin": by_origin,
                }
                for m in ("12", "24")
            },
            "model": "m4",
            "origins_spec": "test",
            "inputs": _read_by(("m4",), ("2018", "2019")),
            **common,
            "tracking": _tracking("h3-test"),
        },
    )
    _write(
        base / "hypotheses" / "h5.json",
        {
            "difference": _interval(-0.03),
            "model": "m4",
            "inputs": _read_by(("m4",), ("2018", "2019", "2020")),
            **common,
            "tracking": _tracking("h5"),
        },
    )
    return base


def test_the_document_holds_every_registered_prediction_against_its_value(root: Path) -> None:
    run = results.load_run(root)
    text = results.document(run, _registration(), load_project_config())
    assert text.startswith("# Results on the locked origins\n\nResearch demo. Not medical advice.")
    assert "registered on 2026-11-01, tag `prereg-v1` (tag object `tttttttttttt`)" in text
    table = text.split("## The registered predictions against the observed values")[1]
    table = table.split("## Every model on the test origins")[0]
    # Primary claims in bold; the 2019 AUC of 0.755 is outside 0.7 to 0.75.
    assert "| **auc_12_2018** |" in table
    assert "| **h2_slope_12** |" in table
    row = next(line for line in table.splitlines() if line.startswith("| **auc_12_2019**"))
    assert row.endswith("| **falsified**: outside the range |")
    row = next(line for line in table.splitlines() if line.startswith("| h1_delta_auc_24"))
    assert "| above 0 to +0.03 |" in row
    assert row.endswith("| within the range |")
    assert "Falsified predictions: auc_12_2019." in table
    # H4: the 2018 slope at 24 months is 0.82 - 0.04 = 0.78, below 0.8.
    assert "| H4 | **no** | slopes 0.820, 0.900, 0.780, 0.860 against [0.8, 1.2] |" in table
    assert "| H1 | yes | absolute difference 0.0040 < 0.02 at 12 months, and +0.0120 > 0" in table
    assert "Hypotheses whose condition failed: H4." in table
    # The other sections read their files.
    assert "## Sensitivity: UNKNOWN as an early stop" in text
    assert (
        "| 2018 | 12 | 1,800 | 0.740 (0.730 to 0.750) | 210 | 0.670 (0.660 to 0.680) | "
        "+0.070 (+0.020 to +0.120) |" in text
    )
    # H3 over both origins at each horizon, with its interval (ADR 0028).
    assert (
        "| 2018 and 2019 (mean) | 24 |  | 0.740 (0.730 to 0.750) |  | 0.670 (0.660 to 0.680) "
        "| +0.060 (+0.020 to +0.100) |" in text
    )
    # The UNKNOWN analysis has the lift (ADR 0029); the single-curve check and H2's
    # secondary statistics are reported (ADR 0017, section H2 of the registration).
    unknown = text.split("## Sensitivity: UNKNOWN as an early stop")[1].split("\n## ")[0]
    assert "| Lift, main | Lift, variant |" in unknown
    assert "ADRs 0014 and 0029" in unknown
    single = text.split("## Sensitivity: one censoring curve for all rows")[1].split("\n## ")[0]
    assert "| 2018 | 12 | 0.730 (0.720 to 0.740) | 0.725 |" in single
    trend = text.split("## The trend over landmark indices (H2)")[1].split("\n## ")[0]
    assert (
        "| M3 minus M2 | 24 | +0.0060 (+0.0030 to +0.0090) | +0.0200 (+0.0100 to +0.0300) |"
        in trend
    )
    assert "H5: the AUC at 12 months minus the mean of 2018 and 2019 is -0.0300" in text
    assert "| M3 minus M2 | +0.0400 (+0.0300 to +0.0500) |" in text
    runs = text.split("## Runs")[1]
    assert "walkforward/unknown-as-stop/m4_2018.json" in runs
    assert "hypotheses/h5.json" in runs


def test_a_run_of_more_than_one_clean_commit_is_refused(root: Path) -> None:
    def changed(relative: str, **tracking: str) -> None:
        path = root / relative
        content = json.loads(path.read_text(encoding="utf-8"))
        content["tracking"].update(tracking)
        _write(path, content)

    run = results.load_run(root)
    assert results.check_one_commit(run.files)["commit"] == COMMIT
    changed("compare/test/m4__m1.json", git_dirty="yes")
    with pytest.raises(RefusedError, match=r"m4__m1\.json: run with uncommitted changes"):
        results.check_one_commit(results.load_run(root).files)
    changed("compare/test/m4__m1.json", git_dirty="no", git_commit="d" * 40)
    with pytest.raises(RefusedError) as refused:
        results.check_one_commit(results.load_run(root).files)
    assert "not from the tagged commit" in str(refused.value)
    assert "the files name 2 commits" in str(refused.value)


def test_files_unlocked_by_different_tags_or_not_logged_are_refused(root: Path) -> None:
    path = root / "hypotheses" / "h5.json"
    content = json.loads(path.read_text(encoding="utf-8"))
    _write(path, {**content, "unlock": {**UNLOCK, "tag_object": "u" * 40}})
    with pytest.raises(RefusedError, match="the files name 2 unlocks"):
        results.check_one_commit(results.load_run(root).files)
    _write(path, {k: v for k, v in content.items() if k != "tracking"})
    with pytest.raises(RefusedError, match=r"h5\.json: not logged"):
        results.check_one_commit(results.load_run(root).files)


def test_an_incomplete_run_names_the_commands_that_complete_it(root: Path) -> None:
    (root / "walkforward" / "m4_2020.json").unlink()
    (root / "hypotheses" / "h3-test.json").unlink()
    with pytest.raises(RefusedError) as refused:
        results.load_run(root)
    said = str(refused.value)
    assert "walkforward --model m4 --origins 2020 --unlock-test" in said
    assert "hypotheses h3 --origins test --unlock-test" in said


def test_the_predictions_come_from_the_registered_block_only(root: Path) -> None:
    run = results.load_run(root)
    cfg = load_project_config()
    with pytest.raises(RefusedError, match="holds no ```json predictions block"):
        results.document(run, "# Pre-registration\n\nRegistered: 2026-11-01\n", cfg)
    with pytest.raises(RefusedError, match="registered twice"):
        results.document(run, _registration([*PREDICTIONS, PREDICTIONS[0]]), cfg)
    unknown = [{"id": "auc_36_2018", "statement": "x", "predicted": 0.7, "low": 0.6, "high": 0.8}]
    with pytest.raises(RefusedError, match="cannot compute"):
        results.document(run, _registration(unknown), cfg)


def test_a_range_with_an_open_end_holds_what_it_says() -> None:
    above = results.Prediction("x", "x", 0.009, 0.0, 0.03, low_exclusive=True)
    assert not above.holds(0.0)
    assert above.holds(1e-9)
    assert above.holds(0.03)
    assert not above.holds(0.0301)
    closed = results.Prediction("y", "y", 0.725, 0.7, 0.75)
    assert closed.holds(0.7)
    assert closed.holds(0.75)
    assert closed.range_text() == "0.7 to 0.75"


@pytest.mark.slow  # over half a second; CI runs every test
def test_the_command_writes_the_document_and_its_calibration_figures(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []

    def registration(commit: str, repo: Path = results.REPO_ROOT) -> str:
        seen.append(commit)
        return _registration()

    monkeypatch.setattr(results, "registration_at", registration)
    doc, figures = tmp_path / "results.md", tmp_path / "figures"
    args = ["--results", str(root), "--doc", str(doc), "--figures", str(figures)]
    assert results.main(args) == 0
    assert seen == [COMMIT]  # the registration as committed with the tag, not the working tree
    text = doc.read_text(encoding="utf-8")
    assert "![results_calibration_12m](figures/results_calibration_12m.png)" in text
    assert sorted(p.name for p in figures.iterdir()) == [
        "results_calibration_12m.png",
        "results_calibration_24m.png",
    ]
    assert results.main(args) == 0  # a second run finds the same document


def test_the_statistics_a_prediction_can_name_are_those_computed(root: Path) -> None:
    assert set(results.observed(results.load_run(root))) == results.statistic_ids()


def test_the_draft_registration_names_computable_predictions_and_passes_the_text_check() -> None:
    """docs/preregistration.md as committed: its block parses, every prediction names a
    statistic the generator computes, every primary claim is registered, and once the
    registration commit replaces the status line with a Registered line, the lock finds no
    placeholder text (ADR 0004)."""
    from trialpulse.eval.lock import find_placeholders

    text = (results.REPO_ROOT / "docs" / "preregistration.md").read_text(encoding="utf-8")
    predictions = results.registered_predictions(text)
    assert set(predictions) <= results.statistic_ids()
    assert set(results.PRIMARY) <= set(predictions)
    for prediction in predictions.values():
        assert prediction.low is None or prediction.high is None or prediction.low < prediction.high
        assert prediction.holds(prediction.predicted), prediction.id
    if "Status: draft, not yet registered." in text:
        # What the registration commit does (section 4, item 4): the status line becomes a
        # Registered line and the draft note goes. Forgetting the note fails the lock.
        registered = text.replace("Status: draft, not yet registered.", "Registered: 2026-11-01")
        assert find_placeholders(registered) != []
        note = re.search(r"^\*\*Draft for Aakrisht's review.*\n\n", registered, re.MULTILINE)
        assert note is not None
        assert find_placeholders(registered.replace(note.group(0), "")) == []


def _edit(path: Path, change: Any) -> None:
    content = json.loads(path.read_text(encoding="utf-8"))
    change(content)
    _write(path, content)


def test_a_prediction_also_falls_with_the_condition_of_its_hypothesis(root: Path) -> None:
    """Section 1 of the registration: falsified outside its range, or when the condition of
    its hypothesis fails. H3's difference inside its range with an interval reaching below 0."""

    def weak(content: dict[str, Any]) -> None:
        content["horizons"]["12"]["difference"] = {
            "estimate": 0.05,
            "ci_low": -0.01,
            "ci_high": 0.11,
        }

    _edit(root / "hypotheses" / "h3-test.json", weak)
    text = results.document(results.load_run(root), _registration(), load_project_config())
    row = next(line for line in text.splitlines() if line.startswith("| h3_difference_12"))
    assert row.endswith("| **falsified**: the condition of H3 failed |")
    assert "Falsified predictions: h3_difference_12, auc_12_2019." in text


@pytest.mark.parametrize(
    ("relative_path", "change", "message"),
    [
        ("compare/test/m3__m2.json",
         lambda c: c["pairs"][0]["inputs"][0].update(sha256="0" * 64),
         "not the scores of the walk-forward result of m3 at 2018-01-01"),
        ("hypotheses/h3-test.json",
         lambda c: c.update(predictions_dir="data/results/walkforward/predictions/unknown-as-stop"),
         "not the main folder"),
        ("hypotheses/h3-test.json", lambda c: c.update(model="m3"), "not of the champion"),
        ("hypotheses/h5.json", lambda c: c.update(model="m2"), "not of the champion"),
        ("compare/test/m3__m2.json", lambda c: c.update(bootstrap_resamples=50),
         "50 bootstrap resamples, not the registered 1000"),
        ("compare/test/m3__m2.json",
         lambda c: c["pairs"][0]["trend"]["12"]["slope"].update(resamples=50),
         "intervals from ['50'] resamples"),
        ("walkforward/m4_2018.json",
         lambda c: c["inputs"].update(cohort_variant="unknown-as-stop"),
         "did not read the main inputs"),
        ("walkforward/unknown-as-stop/m4_2019.json",
         lambda c: c.update(inputs=MAIN_INPUTS),
         "did not read the UNKNOWN variant's inputs"),
    ],
)  # fmt: skip
def test_files_that_did_not_read_what_the_run_wrote_are_refused(
    root: Path, relative_path: str, change: Any, message: str
) -> None:
    _edit(root / relative_path, change)
    with pytest.raises(RefusedError, match="do not hold together") as refused:
        results.document(results.load_run(root), _registration(), load_project_config())
    assert message in str(refused.value)


def test_a_refused_document_leaves_no_figure_behind(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(results, "registration_at", lambda commit, repo=None: "# no block\n")
    figures = tmp_path / "figures"
    args = ["--results", str(root), "--doc", str(tmp_path / "r.md"), "--figures", str(figures)]
    with pytest.raises(RefusedError, match="no ```json predictions block"):
        results.main(args)
    assert not figures.exists()
    assert not (tmp_path / "r.md").exists()


# The record of the locked run and the presentation of Step 12 (ADR 0031).


def test_a_failed_comparison_is_written_as_failed(root: Path) -> None:
    """H1's reading printed "-0.0013 > 0" although the comparison failed (Step 11 open
    question 3). Each part of a condition says how it came out."""
    values = results.observed(results.load_run(root))
    values["h1_delta_auc_12"] = {"estimate": -0.0027}
    values["h1_delta_auc_24"] = {"estimate": -0.0013}
    holds, how = results.hypotheses(values)["H1"]
    assert not holds
    assert (
        how
        == "absolute difference 0.0027 < 0.02 at 12 months, and -0.0013 is not above 0 at 24 months"
    )
    values["h1_delta_auc_12"] = {"estimate": 0.03}
    values["h1_delta_auc_24"] = {"estimate": 0.01}
    assert results.hypotheses(values)["H1"] == (
        False,
        "absolute difference 0.0300 is not below 0.02 at 12 months, and +0.0100 > 0 at 24 months",
    )
    values["h5_difference"] = {"estimate": 0.01}
    assert results.hypotheses(values)["H5"] == (False, "+0.0100 is not below 0")
    values["h5_difference"] = {"estimate": -0.03}
    assert results.hypotheses(values)["H5"] == (True, "-0.0300 < 0")


def test_the_record_is_named_and_a_note_says_only_the_presentation_changed(root: Path) -> None:
    run, cfg = results.load_run(root), load_project_config()
    first = results.document(run, _registration(), cfg)
    assert "Note:" not in first
    assert "**Record:**" not in first
    record = results.Record("a" * 40, "b" * 40)
    again = results.document(run, _registration(), cfg, record=record)
    head = again.split("## The registered predictions")[0]
    assert head.index("**Note: presentation regenerated in Step 12.**") < head.index("**Source:**")
    assert "this file as committed in `aaaaaaa`" in head
    assert "`git diff aaaaaaa -- docs/results.md`" in head
    assert (
        "- **Record:** the results were committed in `aaaaaaaaaaaa`, and the Results blocks of "
        "the registration were filled in `bbbbbbbbbbbb`." in head
    )
    # Nothing else moves: the rest of the document is the same text.
    assert again.split("- **Origins:**")[1] == first.split("- **Origins:**")[1]


REWRITTEN = {  # IDs before and after the history rewrite of 2026-11-30 (ADR 0086)
    "commit": (
        "2ee8498a2fce6ffeceb486f679310a9cecab7005",
        "9b3ea16d49bdddb4035a74f248e875769782a733",
    ),
    "tag_object": (
        "b2af9c072fd1adeb43f266962684c02b66ab5f32",
        "7dcee6dd11f1205bbc961806384fd50e48aaaada",
    ),
    "results": (
        "4991ea5d82b546b768de9de2b09cdc8d848c3073",
        "7762415daac264925ceb6c05f0840de5190171f7",
    ),
    "blocks": (
        "9c635aacf45fccd537fc0b0ec85e7c70e97d2747",
        "e65a5db0ede0c723ee44dc94940a6247b16d9204",
    ),
}


def test_ids_from_before_the_history_rewrite_are_cited_as_old_now_new() -> None:
    """The result files name the registration's old IDs; the note and the Record line cite
    each rewritten ID as old (now new), and a command in the note uses the current ID."""
    unlock = {**UNLOCK, "tag_object": REWRITTEN["tag_object"][0], "commit": REWRITTEN["commit"][0]}
    record = results.Record(REWRITTEN["results"][1], REWRITTEN["blocks"][1])
    note = results._note(record, unlock)[0]
    assert "this file as committed in `4991ea5` (now `7762415`)" in note
    assert "`git diff 7762415 -- docs/results.md`" in note
    assert (
        "the registration is tag object `b2af9c072fd1` (now `7dcee6dd11f1`) on commit "
        "`2ee8498a2fce` (now `9b3ea16d49bd`). The rewrite kept the commit's files and dates "
        "and the tag's tagger, date and message."
    ) in note
    assert results._record_line(record) == [
        "- **Record:** the results were committed in `4991ea5d82b5` (now `7762415daac2`), and "
        "the Results blocks of the registration were filled in `9c635aacf45f` (now "
        "`e65a5db0ede0`)."
    ]
    # IDs the rewrite did not touch are cited alone, and the note says nothing of it.
    assert "rewrite" not in results._note(results.Record("a" * 40, None), UNLOCK)[0]


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return done.stdout.strip()


def test_the_record_is_the_first_commit_after_the_tag_that_added_the_document(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))

    def commit(path: str, text: str) -> str:
        (repo / path).write_text(text, encoding="utf-8")
        _git(repo, "add", path)
        _git(repo, "commit", "-q", "-m", path)
        return _git(repo, "rev-parse", "HEAD")

    tagged = commit("docs/preregistration.md", "registered\n")
    assert results.record_of(tagged, repo) is None  # nothing committed yet
    added = commit("docs/results.md", "first\n")
    blocks = commit("docs/preregistration.md", "registered\nResults\n")
    commit("docs/results.md", "second\n")
    commit("docs/preregistration.md", "registered\nResults\nlater\n")
    assert results.record_of(tagged, repo) == results.Record(added, blocks)
    assert results.record_of("0" * 40, repo) is None  # a commit the history does not hold


_HASH = re.compile(r"`[0-9a-f]{7,40}`")
_NUMBER = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> list[str]:
    """Every number of a results document, outside the note and the record line."""
    kept = [
        line
        for line in text.splitlines()
        if not line.startswith(("**Note: presentation regenerated", "- **Record:**"))
    ]
    return _NUMBER.findall(_HASH.sub("", "\n".join(kept)))


def test_the_regenerated_document_changes_no_number_of_the_record() -> None:
    """docs/results.md as regenerated in Step 12 against the record of the locked run:
    the same numbers in the same order (ADR 0031). Skipped where the history is shallow."""
    repo = results.REPO_ROOT
    tagged = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "-q", "prereg-v1^{commit}"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()  # fmt: skip
    record = results.record_of(tagged, repo) if tagged else None
    if record is None:
        pytest.skip("the tag or the record of the locked run is not in this clone's history")
    old = subprocess.run(
        ["git", "-C", str(repo), "show", f"{record.results}:docs/results.md"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout  # fmt: skip
    new = results.DOC_PATH.read_text(encoding="utf-8")
    assert _numbers(new) == _numbers(old)
    assert len(_numbers(old)) > 500


@pytest.mark.slow  # draws the calibration figures; CI runs every test
def test_the_command_reads_the_registration_and_the_record_through_the_current_id(
    root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The result files name the registration as it was before the history rewrite (ADR
    0086). The command reads the registration, and looks for the record, from the commit's
    current ID; the Registration line keeps the recorded IDs."""
    old, new = REWRITTEN["commit"]
    unlock = {**UNLOCK, "tag_object": REWRITTEN["tag_object"][0], "commit": old}
    monkeypatch.setattr(results, "check_one_commit", lambda files: unlock)
    seen: dict[str, list[str]] = {"registration": [], "record": []}

    def registration(commit: str, repo: Path = results.REPO_ROOT) -> str:
        seen["registration"].append(commit)
        return _registration()

    def record(commit: str, repo: Path = results.REPO_ROOT) -> results.Record:
        seen["record"].append(commit)
        return results.Record(REWRITTEN["results"][1], REWRITTEN["blocks"][1])

    monkeypatch.setattr(results, "registration_at", registration)
    monkeypatch.setattr(results, "record_of", record)
    doc = tmp_path / "results.md"
    args = ["--results", str(root), "--doc", str(doc), "--figures", str(tmp_path / "figures")]
    assert results.main(args) == 0
    assert seen == {"registration": [new], "record": [new]}
    text = doc.read_text(encoding="utf-8")
    assert "tag `prereg-v1` (tag object `b2af9c072fd1`) on commit `2ee8498a2fce`. Every" in text
    assert "the results were committed in `4991ea5d82b5` (now `7762415daac2`)" in text


def test_the_record_of_the_locked_run_is_found_from_the_current_id() -> None:
    """From the registration's current ID, the record is the commit that added
    docs/results.md and the one that filled the Results blocks. From its old ID, which is not
    an ancestor of HEAD, git would walk the whole history and name the first commit that ever
    changed the registration (ADR 0086). Skipped where the history is shallow."""
    repo = results.REPO_ROOT
    old, new = REWRITTEN["commit"]
    record = results.record_of(new, repo)
    if record is None:
        pytest.skip("the record of the locked run is not in this clone's history")
    assert record == results.Record(REWRITTEN["results"][1], REWRITTEN["blocks"][1])
    assert current(old) == new
    walked = results.record_of(old, repo)  # None where the old history is not fetched
    assert walked is None or walked.blocks != record.blocks
