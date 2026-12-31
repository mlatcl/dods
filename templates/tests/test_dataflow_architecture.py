"""Data-flow architecture invariants for a DODS study.

Copy into a study's ``tests/`` directory. Stages are discovered as
``NN_*.md`` files with YAML frontmatter at the repository root. Edit
``READ_ONLY_KEYS`` and ``FORBIDDEN_PATH_ARGS`` to match the study.

See ``tenets/dods/`` in mlatcl/dods for the rules these tests enforce,
including that the populate row is the unit of work. The rule that a stage
declares ``execute:`` is in ``docs/running-a-study.md``.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from referia.config.interface import Interface

ROOT = Path(__file__).resolve().parents[1]

# Interface roles that referia/lynguine only read.
READ_ROLES = ("input", "constants", "parameters")
# Study-specific read-only sidecar keys (CIP-0024 Class B stores).
READ_ONLY_KEYS = ("chunks", "roster", "grounds", "phrases", "turns", "codebook", "grain", "documents")
# Every one of these is written by save_flows.
WRITE_ROLES = ("output", "series", "writedata", "writeseries", "cache", "series_cache")
FORBIDDEN_PATH_ARGS = {"path", "metadata_path", "chunks_path", "parameters_path", "output_path"}

STAGES = sorted(
    p.stem for p in ROOT.glob("[0-9][0-9]_*.md") if p.read_text(encoding="utf-8").startswith("---\n")
)


def _frontmatter(stage: str) -> dict[str, Any]:
    text = (ROOT / f"{stage}.md").read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---", text, re.S)
    assert match is not None, stage
    return yaml.safe_load(match.group(1)) or {}


def _store_paths(block: Any) -> list[str]:
    if block is None:
        return []
    if isinstance(block, list):
        out: list[str] = []
        for item in block:
            out.extend(_store_paths(item))
        return out
    if isinstance(block, dict):
        if "specifications" in block:
            return _store_paths(block["specifications"])
        if "filename" in block:
            directory = str(block.get("directory") or ".").rstrip("/")
            return [f"{directory}/{block['filename']}"]
    return []


def _parent(stage: str) -> str | None:
    inherit = _frontmatter(stage).get("inherit")
    if isinstance(inherit, dict) and inherit.get("filename"):
        return str(inherit["filename"]).removesuffix(".md")
    return None


def _keys_of(path: str) -> set[str]:
    rows = yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))
    if isinstance(rows, list):
        rows = rows[0] if rows else {}
    return set(rows or {}) - {"index"}


def _populate_buttons(frontmatter: dict[str, Any]) -> list[dict[str, Any]]:
    """Every PopulateButton in ``review:``, including those inside a Section."""
    found: list[dict[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "PopulateButton":
                found.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(frontmatter.get("review"))
    return found


def _walk_compute_specs(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        if "function" in node and (
            "field" in node or "args" in node or "row_args" in node or "column_args" in node
        ):
            found.append(node)
        for value in node.values():
            found.extend(_walk_compute_specs(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(_walk_compute_specs(item))
    return found


def test_stages_are_discovered():
    assert STAGES, "no NN_*.md stage configs found at the repository root"


def _along_is_valid(along: Any) -> bool:
    if along is None or along in ("output", "input"):
        return True
    return isinstance(along, dict) and bool(along.get("key"))


def test_at_least_one_stage_is_a_root():
    assert any(_parent(stage) is None for stage in STAGES), "no stage starts the chain"


@pytest.mark.parametrize("stage", STAGES)
def test_stage_inherits_along_the_grain(stage):
    # A grain-changing inherit without along: is rejected by lynguine when the
    # Interface loads, which test_stage_never_reads_and_writes_the_same_store does.
    fm = _frontmatter(stage)
    assert "data" not in fm, f"{stage} hand-assembles stores with data:; use inherit:"
    assert "pack" not in fm, (
        f"{stage} declares pack:; write a tall store and reduce with column_args into an output with select:"
    )
    parent = _parent(stage)
    if parent is None:
        assert isinstance(fm.get("input"), dict) and fm["input"].get("mapping") == {}, (
            f"{stage} does not inherit, so it is a root and must declare input with mapping: {{}}"
        )
    else:
        along = fm["inherit"].get("along")
        assert _along_is_valid(along), (
            f"{stage} has inherit.along={along!r}; use output, input, or {{key: <foreign_key>}}"
        )
        assert (ROOT / f"{parent}.md").exists(), f"{stage} inherits missing {parent}.md"
        assert parent[:2] <= stage[:2], f"{stage} inherits from later stage {parent}"
        seen = {stage}
        while parent is not None:
            assert parent not in seen, f"{stage} has an inheritance cycle through {parent}"
            seen.add(parent)
            parent = _parent(parent)


@pytest.mark.parametrize("stage", STAGES)
def test_stage_never_reads_and_writes_the_same_store(stage):
    iface = Interface.from_file(user_file=f"{stage}.md", directory=str(ROOT))
    reads: set[str] = set()
    for role in READ_ROLES + READ_ONLY_KEYS:
        reads |= set(_store_paths(iface.get(role)))
    writes: set[str] = set()
    for role in WRITE_ROLES:
        writes |= set(_store_paths(iface.get(role)))

    assert writes, f"{stage} declares no output store"
    assert reads.isdisjoint(writes), f"{stage} reads and writes the same store: {reads & writes}"


def test_every_writable_store_has_one_owning_stage():
    owner: dict[str, str] = {}
    for stage in STAGES:
        fm = _frontmatter(stage)
        own: set[str] = set()
        for role in WRITE_ROLES:
            own |= set(_store_paths(fm.get(role)))
        for path in own:
            assert path not in owner, (
                f"{stage} writes {path}, already owned by {owner[path]}; "
                "read upstream stores through inherit: or a read-only key, never series:/output:"
            )
            owner[path] = stage


@pytest.mark.parametrize("stage", STAGES)
def test_singleton_outputs_declare_their_index(stage):
    fm = _frontmatter(stage)
    for role in ("output", "cache"):
        block = fm.get(role)
        if isinstance(block, dict) and "select" in block:
            assert block.get("index"), f"{stage} {role} declares select: without an explicit index:"


@pytest.mark.parametrize("stage", STAGES)
def test_compute_receives_data_not_file_paths(stage):
    fm = _frontmatter(stage)
    for spec in _walk_compute_specs(fm):
        bad = set(spec.get("args") or {}) & FORBIDDEN_PATH_ARGS
        assert not bad, f"{stage} passes file path args {bad} to {spec.get('function')}"


@pytest.mark.parametrize("stage", STAGES)
def test_populate_grain_matches_the_unit_of_work(stage):
    # grain: corpus visits one row, so batch keys cannot iterate units.
    # all: true is the per-unit populate path and must name batch and concurrency.
    fm = _frontmatter(stage)
    for entry in _populate_buttons(fm):
        args = entry.get("args") or {}
        field = entry.get("field")
        grain = args.get("grain")
        if grain == "corpus":
            assert args.get("all") is not True, (
                f"{stage} {field} sets grain: corpus and all: true; "
                "corpus grain visits one row, so batch keys cannot iterate units"
            )
            assert "batch" not in args, (
                f"{stage} {field} sets grain: corpus and batch; "
                "corpus grain is a singleton reduction, not a populate batch"
            )
            assert "concurrency" not in args, (
                f"{stage} {field} sets grain: corpus and concurrency; "
                "corpus grain visits one row"
            )
        if args.get("all") is True:
            assert grain != "corpus", (
                f"{stage} {field} sets all: true and grain: corpus; "
                "per-unit populate cannot run at corpus grain"
            )
            assert args.get("batch"), f"{stage} {field} sets all: true without batch"
            assert args.get("concurrency"), (
                f"{stage} {field} sets all: true without concurrency"
            )


@pytest.mark.parametrize("stage", STAGES)
def test_stage_with_a_button_declares_execute(stage):
    # Without execute:, referia run opens and saves the stage, computes nothing
    # and still succeeds. An empty list records that the stage is worked by hand.
    fm = _frontmatter(stage)
    buttons = {str(entry.get("field")) for entry in _populate_buttons(fm)}
    if not buttons:
        return
    assert "execute" in fm, (
        f"{stage} has PopulateButtons {sorted(buttons)} but no execute:; "
        "list the buttons a run presses, or declare execute: [] if it is only worked by hand"
    )
    execute = fm["execute"]
    assert isinstance(execute, list), f"{stage} execute: must be a list, got {execute!r}"
    unknown = set(execute) - buttons
    assert not unknown, f"{stage} execute: names no such PopulateButton: {sorted(unknown)}"


@pytest.mark.parametrize("stage", STAGES)
def test_refresh_marks_reach_every_row(stage):
    # referia runs a top-level compute: on every row only for an inline_list.
    # In other layouts a run marks the first row and silently misses the rest.
    fm = _frontmatter(stage)
    # A corpus-grain button has one row, so the first row is all of it.
    args = [entry.get("args") or {} for entry in _populate_buttons(fm)]
    marks = {a.get("refresh_if") for a in args if a.get("grain") != "corpus"} - {None}
    computed: set[str] = set()
    for spec in _walk_compute_specs(fm.get("compute")):
        field = spec.get("field")
        computed |= set(field if isinstance(field, list) else [field])
    if not marks & computed:
        return
    iface = Interface.from_file(user_file=f"{stage}.md", directory=str(ROOT))
    layout = (iface.get("display") or {}).get("layout")
    assert layout == "inline_list", (
        f"{stage} computes {sorted(marks & computed)} to mark rows for refresh, "
        f"but its layout is {layout!r}; only inline_list computes every row"
    )


def test_parameters_are_disjoint_from_constants_and_inherited_parameters():
    constant_keys: set[str] = set()
    for stage in STAGES:
        for path in _store_paths(_frontmatter(stage).get("constants")):
            constant_keys |= _keys_of(path)

    params: dict[str, set[str]] = {}
    for stage in STAGES:
        keys: set[str] = set()
        for path in _store_paths(_frontmatter(stage).get("parameters")):
            keys |= _keys_of(path)
        params[stage] = keys
        assert keys.isdisjoint(constant_keys), (
            f"{stage} parameters duplicate constants: {keys & constant_keys}"
        )

    for stage in STAGES:
        ancestor = _parent(stage)
        while ancestor is not None:
            overlap = params[stage] & params.get(ancestor, set())
            assert not overlap, f"{stage} parameters collide with inherited {ancestor}: {overlap}"
            ancestor = _parent(ancestor)
