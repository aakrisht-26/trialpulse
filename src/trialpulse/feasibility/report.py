"""Part h: render docs/feasibility_report.md from the saved part results.

The report states each criterion's measured value and whether it is met. It does not
state the overall GO or NO-GO decision; Aakrisht records that after review.
"""

import csv
import datetime as dt
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from trialpulse.config import REPO_ROOT, ProjectConfig
from trialpulse.feasibility.checks import wilson_interval

Result = Mapping[str, Any] | None


@dataclass(frozen=True)
class Criterion:
    label: str
    threshold: str
    part: str
    measure: Callable[[Mapping[str, Any]], tuple[str, bool | None]]


def _pct(x: float | None, digits: int = 1) -> str:
    return "n/a" if x is None else f"{x * 100:.{digits}f}%"


def _num(x: float | int | None) -> str:
    return "n/a" if x is None else f"{x:,}"


def _at_least(value: float | int | None, floor: float) -> bool | None:
    return None if value is None else value >= floor


def read_manual_results(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


SPOT_CHECK_NOT_DONE = (
    "not done, on purpose (ADR 0087), because the automated version check of ADR 0011 replaced it"
)


def _spot_check_recorded(manual: list[dict[str, str]]) -> list[dict[str, str]]:
    return [r for r in manual if r.get("result", "").strip()]


def _spot_check_status(manual: list[dict[str, str]]) -> str:
    """The optional human spot check (ADR 0011): shown for information, never a criterion.

    With no result recorded, it says the check was left undone on purpose (ADR 0087)."""
    done = _spot_check_recorded(manual)
    if not done:
        return SPOT_CHECK_NOT_DONE
    passed = sum(1 for r in done if r["result"].strip().casefold() == "pass")
    return f"{len(done)} of {len(manual) or 10} recorded ({passed} pass)"


def _repo_relative(path: str) -> str:
    """A path inside the repository, written relative to it, so the report names no
    machine's folders; any other path is written as given."""
    try:
        return Path(path).relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path


def _version_check_measure(r: Mapping[str, Any]) -> tuple[str, bool | None]:
    o = r["overall"]
    unexplained = int(r.get("unexplained", 0))
    measured = (
        f"{_pct(o['share'])} ({o['agree']:,} of {o['total']:,} fields, {r['versions']} versions); "
        f"{unexplained} mismatch{'' if unexplained == 1 else 'es'} without a known cause"
    )
    met = (
        o["share"] is not None and o["share"] >= 0.95 and unexplained == 0 and r["versions"] >= 100
    )
    return measured, met


CRITERIA: tuple[Criterion, ...] = (
    Criterion(
        "Cohort trials",
        ">= 200,000",
        "c",
        lambda r: (_num(r["cohort_trials"]), _at_least(r["cohort_trials"], 200_000)),
    ),
    Criterion(
        "last_update_post_date present on versions",
        ">= 99%",
        "c",
        lambda r: (
            _pct(r["last_update_post_date_coverage"], 2),
            _at_least(r["last_update_post_date_coverage"], 0.99),
        ),
    ),
    Criterion(
        "Automated agreement on compared fields",
        ">= 95%",
        "d",
        lambda r: (_pct(r["overall"]["share"]), _at_least(r["overall"]["share"], 0.95)),
    ),
    Criterion(
        "Automated version check (part e, ADR 0011)",
        ">= 95% of fields across 100 versions, every mismatch with a known cause",
        "e",
        _version_check_measure,
    ),
    Criterion(
        "Early stops in the cohort",
        ">= 20,000",
        "c",
        lambda r: (_num(r["early_stops"]), _at_least(r["early_stops"], 20_000)),
    ),
    Criterion(
        "why_stopped present among early stops",
        ">= 80%",
        "c",
        lambda r: (_pct(r["why_stopped_coverage"]), _at_least(r["why_stopped_coverage"], 0.80)),
    ),
    Criterion(
        "API v2 delta pull works end to end",
        "works",
        "g",
        lambda r: (
            f"{_num(r['delta']['records'])} records in {r['delta']['pages']} pages",
            r["delta"]["records"] == r["delta"]["total_count"],
        ),
    ),
)


def _verdict(met: bool | None, unknown: str) -> str:
    return unknown if met is None else ("Yes" if met else "No")


def _status_word(result: Result) -> str:
    if result is None:
        return "not run"
    return str(result.get("status", "unknown")).replace("_", " ")


def _criteria_table(results: Mapping[str, Result], manual: list[dict[str, str]]) -> list[str]:
    lines = ["| Criterion | Threshold | Measured | Met? |", "| --- | --- | --- | --- |"]
    rows: list[tuple[str, str, str, str]] = []
    for c in CRITERIA:
        result = results.get(c.part)
        if result is None or result.get("status") != "done":
            rows.append((c.label, c.threshold, f"part {c.part} {_status_word(result)}", "Blocked"))
            continue
        measured, met = c.measure(result)
        rows.append((c.label, c.threshold, measured, _verdict(met, "?")))
    lines += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    if manual:
        lines += [
            "",
            "Optional human spot check (no criterion depends on it): "
            f"{_spot_check_status(manual)}.",
        ]
    return lines


def criteria_met(results: Mapping[str, Result]) -> tuple[bool, list[str]]:
    """Whether every automated criterion is met, and the labels of those that are not."""
    failing = []
    for c in CRITERIA:
        result = results.get(c.part)
        if result is None or result.get("status") != "done" or c.measure(result)[1] is not True:
            failing.append(c.label)
    return not failing, failing


def decision_line(results: Mapping[str, Result]) -> str:
    """ADR 0011: Step 2 is GO when every automated criterion is met; otherwise no decision."""
    ok, failing = criteria_met(results)
    if ok:
        return (
            "**Decision: GO.** Every automated criterion is met. Under ADR 0011 (Aakrisht, "
            "2026-09-30), Step 2 is GO when every automated criterion passes."
        )
    return (
        "**Decision: not stated.** Not every automated criterion is met ("
        + "; ".join(failing)
        + "). Under ADR 0011, no decision is stated until they all pass."
    )


def _part_a(r: Mapping[str, Any]) -> list[str]:
    lines = [
        f"- Revision `{r['revision']}` (commit `{r['commit']}`), {r['files']} Parquet files, "
        f"{r['bytes'] / 1e6:,.1f} MB, in `{_repo_relative(r['path'])}`."
    ]
    configs = list(r.get("configs") or [])
    others = [c for c in configs if c != "core"]
    if configs:
        line = f"- Configs published at this revision: {', '.join(f'`{c}`' for c in configs)}."
        if others:
            line += (
                f" Only `core` is used. Adopting {', '.join(f'`{c}`' for c in others)} would "
                "need an ADR (SPEC.md Section 7)."
            )
        lines.append(line)
    return lines


# Name matches that are not the list field they resemble.
NAME_MATCH_NOTES: dict[str, str] = {
    "intervention_model": "the study design (for example parallel or single group), not a list "
    "of interventions",
    "intervention_model_description": "free text about the design, not a list of interventions",
    "is_fda_regulated_device": "a yes or no regulatory flag, not a list of interventions",
    "is_fda_regulated_drug": "a yes or no regulatory flag, not a list of interventions",
    "is_unapproved_device": "a yes or no regulatory flag, not a list of interventions",
}


PER_VERSION_LABELS: dict[str, str] = {
    "phases": "phases",
    "conditions": "conditions",
    "interventions": "interventions",
    "arm_count": "arm counts",
    "locations": "locations",
}
CARD_NOTE = (
    "The Parquet schema can be read only after access is granted. The dataset card describes "
    "`core` as one row per (nct_id, nct_version) with 96 scalar protocol-section columns, and "
    "lists `interventions` and `locations` as planned separate per-version configs, so those "
    "two are expected to be absent from `core`. Phases and conditions are lists in the "
    "registry and are not among the card's key columns. Arm counts are not mentioned."
)


def _per_version_columns(r: Mapping[str, Any] | None) -> list[str]:
    lines = [
        "Per-version columns in the core config:",
        "",
        "| Field | Per-version column in core | Columns |",
        "| --- | --- | --- |",
    ]
    for key, label in PER_VERSION_LABELS.items():
        if r is None:
            lines.append(f"| {label} | Not verifiable yet (part b blocked) | n/a |")
            continue
        cols = r["list_fields"].get(key, [])
        has = r.get("per_version_columns", {}).get(key, bool(cols))
        shown = ", ".join(f"`{c}`" for c in cols) or "none"
        lines.append(f"| {label} | {'Yes' if has else 'No'} | {shown} |")
    if r is None:
        lines += ["", CARD_NOTE]
        return lines
    if "field_name_matches" in r:
        nested = list(r.get("nested_columns") or [])
        lines += [
            "",
            f"Evidence: all {len(r['columns'])} columns are listed in the data dictionary; "
            f"{len(nested) or 'none'} of them {'is' if len(nested) == 1 else 'are'} list, struct "
            "or map typed"
            + (f" ({', '.join(f'`{c}`' for c in nested)})" if nested else "")
            + ". Columns whose name has a token starting like the field:",
            "",
            "| Field | Name matches | What they are |",
            "| --- | --- | --- |",
        ]
        for key, label in PER_VERSION_LABELS.items():
            matches = r["field_name_matches"].get(key, [])
            shown = ", ".join(f"`{c}`" for c in matches) or "none"
            notes = "; ".join(
                f"`{c}`: {NAME_MATCH_NOTES[c]}" for c in matches if c in NAME_MATCH_NOTES
            )
            lines.append(f"| {label} | {shown} | {notes or ('n/a' if not matches else '')} |")
    personal = list(r.get("personal_data_columns") or [])
    in_text: dict[str, int] = dict(r.get("personal_data_in_text") or {})
    if personal or in_text:
        lines += [
            "",
            f"Personal data (SPEC.md Section 2): core holds {len(personal)} columns that name "
            f"a person ({', '.join(f'`{c}`' for c in personal)}). Beyond them, person names and "
            "contact details also appear inside other columns. Counts over each trial's latest "
            "version (no value was read out, and this report shows none):",
            "",
        ]
        lines += [
            f"- {label}: {_num(n)} trial{'' if n == 1 else 's'}" for label, n in in_text.items()
        ]
        lines += [
            "",
            "So Step 3 must do more than drop the named columns: it must remove email addresses "
            "from free text, and it must not store or display individual sponsors' names (for "
            "example by keying sponsors of the INDIV class by a hash).",
        ]
    drift = r.get("type_drift") or {}
    if drift:
        lines += [
            "",
            f"Schema drift: {len(drift)} columns have a different Parquet type in some of the "
            f"files ({', '.join(f'`{c}`' for c in sorted(drift))}); the data dictionary shows "
            "the types by file. Step 3 must type these columns explicitly.",
        ]
    return lines


def _part_b(r: Mapping[str, Any]) -> list[str]:
    vpt = r.get("versions_per_trial", {})
    lines = [
        f"- {_num(r['rows'])} versions across {_num(r['trials'])} trials; "
        f"{_num(r['duplicate_version_rows'])} duplicate (nct_id, nct_version) rows.",
        f"- Versions per trial: median {vpt.get('median')}, p90 {vpt.get('p90')}, "
        f"max {vpt.get('max')}, mean {vpt.get('mean', 0):.2f}.",
        f"- {len(r['columns'])} columns; full list in "
        "[data_dictionary_history.md](data_dictionary_history.md).",
        f"- Missing expected columns: {', '.join(r['missing_key_columns']) or 'none'}.",
        "- Date ranges: "
        + "; ".join(f"`{k}` {v[0]} to {v[1]}" for k, v in r["date_ranges"].items())
        + ".",
        "",
        *_per_version_columns(r),
        "",
        "Other fields looked for:",
        "",
        "| Field | Matching columns |",
        "| --- | --- |",
    ]
    for name, cols in r["list_fields"].items():
        if name in PER_VERSION_LABELS:
            continue
        lines.append(f"| {name} | {', '.join(f'`{c}`' for c in cols) or 'none'} |")
    lines += ["", "Share of ESTIMATED post dates by year of last_update_post_date:", ""]
    lines += ["| Year | Versions | ESTIMATED |", "| --- | --- | --- |"]
    for row in r["estimated_post_date_share_by_year"]:
        lines.append(f"| {row['year']} | {_num(row['versions'])} | {_pct(row['share'])} |")
    return lines


def _part_c(r: Mapping[str, Any]) -> list[str]:
    groups = ["TERMINATED", "WITHDRAWN", "COMPLETED", "UNKNOWN", "open", "other"]
    lines = [
        f"- Cohort: {_num(r['cohort_trials'])} trials; early stops {_num(r['early_stops'])}; "
        f"why_stopped present for {_pct(r['why_stopped_coverage'])} of early stops.",
        f"- Data cutoff (max last_update_post_date): {r['data_cutoff']}.",
        "- The cohort uses each trial's latest version for study type, first-post date and "
        f"status. {_num(r.get('trials_with_changing_study_type'))} trials changed study type "
        "between versions; which version's study type defines the population is for Step 4 "
        "to settle.",
        "",
        "| First-post year | " + " | ".join(groups) + " |",
        "| --- |" + " --- |" * len(groups),
    ]
    for year, counts in sorted(r["status_by_first_post_year"].items()):
        lines.append(f"| {year} | " + " | ".join(_num(counts.get(g, 0)) for g in groups) + " |")
    return lines


def _part_d(r: Mapping[str, Any]) -> list[str]:
    source = r.get("api_source") or {}
    lines = [
        f"- Sampled {r['sampled']} cohort trials (seeded); {r['comparable']} comparable. "
        f"Excluded: {r['excluded'] or 'none'}.",
        f"- Official records: {source.get('kind', 'part g bulk pull')}; API data timestamp "
        f"{source.get('data_timestamp', 'n/a')}; dataset cutoff {r.get('data_cutoff', 'n/a')}.",
        f"- Overall agreement: {_pct(r['overall']['share'])} "
        f"({r['overall']['agree']} of {r['overall']['total']} field comparisons); "
        f"{r['trials_fully_agreeing']} trials agree on every field.",
        "",
        "| Field | Agree | Share |",
        "| --- | --- | --- |",
    ]
    for name, v in r["per_field"].items():
        lines.append(f"| {name} | {v['agree']} of {v['total']} | {_pct(v['share'])} |")
    mismatches = r.get("mismatches") or []
    if mismatches:
        lines += ["", "Trials with a mismatch (fields that differ):", ""]
        for m in mismatches:
            notes = m.get("explanations") or {}
            parts = [f"{f} ({notes[f]})" if f in notes else f for f in m["fields"]]
            lines.append(f"- {m['nct_id']}: {', '.join(parts)}")
        explained = sum(len(m.get("explanations") or {}) for m in mismatches)
        total = sum(len(m["fields"]) for m in mismatches)
        lines += [
            "",
            f"{explained} of the {total} field mismatches have a known systematic cause (labeled "
            "above). They still count as mismatches in the agreement share, which uses the "
            "strict comparison.",
        ]
    return lines


def _part_i(r: Mapping[str, Any]) -> list[str]:
    dates, statuses = r["date_agreement"], r["status_agreement"]
    lines = [
        f"- {r['trials']} trials from the part f cache (read from the cache only, no request): "
        f"{r['versions_in_logs']:,} versions in the official change logs, "
        f"{r['versions_in_dataset']:,} in the dataset; {r['trials_with_the_same_versions']} trials "
        "have the same version list"
        + (
            f", and {r['versions_posted_after_logs']} dataset versions were posted after the "
            "change logs were fetched"
            if r["versions_posted_after_logs"]
            else ""
        )
        + ".",
        f"- Submitted date agrees for {dates['agree']:,} of {dates['total']:,} versions "
        f"({_pct(dates['agree'] / dates['total'] if dates['total'] else None)}). The change "
        "log dates each version by its submission; it holds no posted date, so the dataset's "
        "last_update_post_date cannot be checked this way.",
        f"- Status agrees for {statuses['agree']:,} of {statuses['total']:,} versions "
        f"({_pct(statuses['agree'] / statuses['total'] if statuses['total'] else None)}).",
    ]
    missing = r.get("trials_missing_from_dataset") or []
    if missing:
        lines.append(f"- Trials with a change log but not in the dataset: {', '.join(missing)}.")
    if r["mismatches"]:
        lines += ["", "Differences (trial, version and field):", ""]
        for m in r["mismatches"]:
            notes = m.get("explained") or {}
            parts = [f"only in the change log: {m['only_in_log']}"] if m["only_in_log"] else []
            if m["missing_from_log"]:
                parts.append(f"missing from the change log: {m['missing_from_log']}")
            parts += [f"version {v} submitted date" for v in m["date_mismatches"]]
            parts += [
                f"version {v} status" + (f" ({notes[str(v)]})" if str(v) in notes else "")
                for v in m["status_mismatches"]
            ]
            lines.append(f"- {m['nct_id']}: {'; '.join(parts)}")
    return lines


CHECKLIST_LABELS: dict[str, str] = {
    "last_update_submit_date": "Submitted",
    "overall_status": "Status",
    "study_type": "Study type",
    "study_first_post_date": "First posted",
    "start_date": "Start",
    "start_date_type": "Start type",
    "primary_completion_date": "Primary completion",
    "primary_completion_date_type": "Primary completion type",
    "enrollment_count": "Enrollment",
    "enrollment_type": "Enrollment type",
    "lead_sponsor_class": "Sponsor class",
}


VERSION_FIELD_LABELS: dict[str, str] = {
    "submitted_date": "submitted date",
    "overall_status": "status",
    "study_type": "study type",
    "study_first_post_date": "first posted",
    "start_date": "start date",
    "primary_completion_date": "primary completion",
    "enrollment_count": "enrollment count",
    "enrollment_type": "enrollment type",
    "lead_sponsor_class": "sponsor class",
}


def _part_e(r: Mapping[str, Any]) -> list[str]:
    o = r["overall"]
    lines = [
        f"- {r['trials']} cohort trials with at least 2 versions (seeded); version 0 and one "
        f"seeded later version of each: {r['versions']} versions, compared field by field with "
        "the same versions from the internal history endpoint (verification only, 20 requests "
        "per minute or less, cached projections). The check needs "
        f"{r.get('responses_needed', r['versions'] + r['trials'])} responses (a change log per "
        f"trial and each compared version); the last run requested {r['requests_this_run']} of "
        f"them and read the rest from the cache; {len(r.get('failures') or {})} trials failed "
        "to fetch.",
        f"- Agreement: {_pct(o['share'])} ({o['agree']:,} of {o['total']:,} fields); "
        f"{r.get('unexplained', 0)} mismatches without a known cause. Dates are compared at the "
        "dataset's precision.",
        "",
        "| Field | Agree |",
        "| --- | --- |",
    ]
    for name, v in r["per_field"].items():
        lines.append(f"| {VERSION_FIELD_LABELS.get(name, name)} | {v['agree']} of {v['total']} |")
    if r["mismatches"]:
        lines += [
            "",
            "Mismatches (trial, version, field: dataset value, official value; cause):",
            "",
        ]
        for m in r["mismatches"]:
            lines.append(
                f"- {m['nct_id']} version {m['version']}, "
                f"{VERSION_FIELD_LABELS.get(m['field'], m['field'])}: {m['dataset']}, "
                f"{m['official']}; {m['cause']}"
            )
    spot = r.get("spot_check") or {}
    fields = [f for f in spot.get("fields", []) if f in CHECKLIST_LABELS]
    if spot.get("rows"):
        lines += [
            "",
            "Optional human spot check (ADR 0011: no criterion depends on it). For each trial, "
            "open its Record History page, select the earliest version (its submitted date is in "
            "the Submitted column), and compare these version 0 values; dates are at the "
            f"dataset's precision. Record pass or fail in `{spot['results_file']}`.",
            "",
            "| Trial | Record History | " + " | ".join(CHECKLIST_LABELS[f] for f in fields) + " |",
            "| --- | --- |" + " --- |" * len(fields),
        ]
        for row in spot["rows"]:
            values = " | ".join("" if row.get(f) is None else str(row[f]) for f in fields)
            lines.append(f"| {row['nct_id']} | [history]({row['record_history_url']}) | {values} |")
    return lines


def _part_f(r: Mapping[str, Any]) -> list[str]:
    lines = [
        f"- Sampled {r['sampled']} trials from the {r.get('sample_source', 'cohort')}; "
        f"audited {r['trials_audited']} ({r['multi_version_trials']} with more than one "
        f"version); {len(r['failures'])} failed.",
        f"- Mode: `{r['mode']}`; {_num(r['versions_fetched'])} version snapshots fetched of "
        f"{_num(r['versions_in_change_logs'])} versions in the change logs; "
        f"{_num(r.get('requests_needed', r['trials_audited'] + r['versions_fetched']))} "
        "requests in total at 20 per minute or less (one per change log and version); the "
        f"last run made {_num(r['requests_this_run'])} of them in "
        f"{r['elapsed_minutes_this_run']} minutes, the rest came from the cache.",
    ]
    original = r.get("original_run")
    if original:
        lines.append(
            "- This run read the cache only (offline mode, any request would have failed). "
            f"The run that fetched the data made {_num(original.get('requests_this_run'))} "
            f"requests in {original.get('elapsed_minutes_this_run')} minutes "
            f"(finished {original.get('finished_at')})."
        )
    lines += [
        "",
        "| Field | Changed after version 0 | Share of sampled | 95% interval (Wilson) "
        "| Share among multi-version | Under 3%? |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name, v in r["fields"].items():
        ci = wilson_interval(v["changed"], v["trials"])
        shown_ci = f"{_pct(ci[0])} to {_pct(ci[1])}" if ci else "n/a"
        lines.append(
            f"| {name} | {v['changed']} of {v['trials']} | {_pct(v['share'])} | {shown_ci} | "
            f"{_pct(v['share_among_multi_version'])} | {'Yes' if v['under_threshold'] else 'No'} |"
        )
    lines += [
        "",
        "The rule compares the measured share with 3%. The interval shows the sampling "
        "uncertainty of a 150-trial sample and does not change the rule.",
    ]
    if "phase_group" in r["fields"]:
        at_v0 = r.get("phase_group_at_version_0", {})
        lines += [
            "",
            "`phase_group` maps each version's phases to early (Early Phase 1, Phase 1), mid "
            "(Phase 1/2, Phase 2), late (Phase 2/3, Phase 3), post_approval (Phase 4) or na "
            "(NA, or no phase recorded); any other combination is `other`. Groups at version "
            "0: " + (", ".join(f"{k} {v}" for k, v in at_v0.items()) or "n/a") + ".",
        ]
    for name, why in r.get("not_audited", {}).items():
        lines.append(f"\nNot audited: `{name}`: {why}.")
    return lines


def _part_g(r: Mapping[str, Any]) -> list[str]:
    d, b = r["delta"], r["bulk"]
    s = b["summary"]
    lines = [
        f"- API version {r['api_version'].get('apiVersion')}, data timestamp "
        f"{r['api_version'].get('dataTimestamp')}.",
        f"- Delta pull since {d['since']}: filter `{d['filter']}`; {_num(d['records'])} records "
        f"of {_num(d['total_count'])} reported, {d['pages']} pages, "
        f"{d['elapsed_seconds_this_run']} s in the last run "
        f"({d['pages_from_cache']} pages from cache).",
        f"- Cohort bulk pull: filter `{b['filter']}`; {_num(b['records'])} records of "
        f"{_num(b['total_count'])} reported, {b['pages']} pages, "
        f"{b['elapsed_seconds_this_run']} s in the last run ({b['pages_from_cache']} pages from "
        f"cache); {_num(s['trials'])} unique trials in `{b['parquet']}` "
        f"({s['file_bytes'] / 1e6:,.1f} MB, not committed).",
        f"- Current records (official API, not the dataset): "
        f"{_num(s['current_early_stops'])} TERMINATED or WITHDRAWN, why_stopped present for "
        f"{_pct(s['current_why_stopped_coverage'])} of them.",
        f"- Present in the bulk pull: phases {_pct(s['share_with_phases'])}, conditions "
        f"{_pct(s['share_with_conditions'])}, MeSH browse branches "
        f"{_pct(s['share_with_browse_branches'])}, MeSH terms {_pct(s['share_with_mesh_terms'])}, "
        f"MeSH ancestors {_pct(s['share_with_mesh_ancestors'])}, interventions "
        f"{_pct(s['share_with_interventions'])}, arm groups {_pct(s['share_with_arm_groups'])}, "
        f"locations {_pct(s['share_with_locations'])}.",
        "",
        "JSON paths of every field TrialPulse will ingest, with presence in the delta pull "
        "(among the records each field applies to):",
        "",
        "| Field | JSON path | Present |",
        "| --- | --- | --- |",
    ]
    for name, v in r["field_presence"].items():
        present = f"{_pct(v['share'])} of {_num(v['applicable'])}"
        if not v.get("share"):
            present += " (not returned by API v2: not available to ingest)"
        lines.append(f"| {name} | `{v['path']}` | {present} |")
    return lines


RENDERERS: dict[str, Callable[[Mapping[str, Any]], list[str]]] = {
    "a": _part_a,
    "b": _part_b,
    "c": _part_c,
    "d": _part_d,
    "e": _part_e,
    "f": _part_f,
    "g": _part_g,
    "i": _part_i,
}
TITLES = {
    "a": "a. Download",
    "b": "b. Profile",
    "c": "c. Cohort counts",
    "d": "d. Automated check against API v2",
    "e": "e. Automated version check (ADR 0011)",
    "f": "f. Stability audit of list fields",
    "g": "g. API v2 check",
    "i": "i. Version history against the official change logs",
}


def _stable_fields(results: Mapping[str, Result]) -> list[str]:
    f = results.get("f")
    if f is None or f.get("status") != "done":
        return ["Not yet measured (part f has not completed)."]
    passing = [n for n, v in f["fields"].items() if v["under_threshold"]]
    failing = [n for n, v in f["fields"].items() if not v["under_threshold"]]
    return [
        f"- Pass (changed in under 3% of sampled trials): {', '.join(passing) or 'none'}.",
        f"- Fail: {', '.join(failing) or 'none'}.",
        "- Not audited: MeSH terms, MeSH ancestors and browse branches. NLM derives them from "
        "the current conditions, and version snapshots carry no derivedSection.",
    ]


def catch_up_line(cutoff: str, today: dt.date) -> str:
    """How far the live system must catch up with API v2 updates from the dataset cutoff."""
    days = (today - dt.date.fromisoformat(cutoff[:10])).days
    return (
        f"- Catch-up for the live system: API v2 updates posted after the cutoff ({cutoff[:10]}) "
        f"up to the report date ({today.isoformat()}): {days} days, about "
        f"{days / 30.4375:.1f} months."
    )


def render_report(
    results: Mapping[str, Result],
    manual: list[dict[str, str]],
    cfg: ProjectConfig,
    today: dt.date | None = None,
) -> str:
    today = today or dt.date.today()
    lines = [
        "# Feasibility report (Step 2)",
        "",
        "Generated by `uv run python -m trialpulse.feasibility.spike --part h` from the "
        f"saved part results, on {today.isoformat()}. Rerun it after any part changes.",
        "",
        decision_line(results),
        "",
        f"Dataset: `{cfg.dataset.repo_id}`, config `{cfg.dataset.config_name}`, pinned "
        f"revision `{cfg.dataset.revision or 'not pinned yet'}`.",
        "",
        "## Criteria",
        "",
        *_criteria_table(results, manual),
        "",
        "## Current-record-only fields and the under-3% stability rule",
        "",
        *_stable_fields(results),
    ]
    for part, title in TITLES.items():
        result = results.get(part)
        lines += ["", f"## {title}", "", f"Status: **{_status_word(result)}**."]
        if result is None:
            continue
        if result.get("status") in {"blocked", "failed"}:
            lines.append(f"Reason: {result.get('reason') or result.get('error')}")
            if part == "b":
                lines += ["", *_per_version_columns(None)]
            continue
        renderer = RENDERERS.get(part)
        if renderer and result.get("status") == "done":
            lines += ["", *renderer(result)]
            if part == "c" and result.get("data_cutoff"):
                lines.append(catch_up_line(str(result["data_cutoff"]), today))
            spot = result.get("spot_check") or {}
            if part == "e" and spot.get("rows") and not _spot_check_recorded(manual):
                lines += ["", f"Spot check {SPOT_CHECK_NOT_DONE}."]
    return "\n".join(lines) + "\n"
