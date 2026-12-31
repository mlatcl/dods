"""Run the whole chain in a copy of the study, as an analyst would.

These tests use the invented example corpus. Keep them when the corpus changes,
with a few small documents that can be made public in its place.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUILT = shutil.ignore_patterns(
    ".git", ".venv*", "_runs", "_snapshots", "_variants", ".referia-run", "__pycache__",
    "_*_cache.*", "corpus_metadata.yml", "chunks.yml", "extracts.yml", "summary.yml",
)


def _run(study: Path, *options: str) -> subprocess.CompletedProcess:
    referia = Path(sys.executable).with_name("referia")
    return subprocess.run(
        [str(referia), "run", "--root", ".", "--compute-profile", "development",
         "--no-snapshot", "--yes", *options],
        cwd=study, capture_output=True, text=True, timeout=120,
    )


def _run_ok(study: Path, *options: str) -> None:
    done = _run(study, *options)
    assert done.returncode == 0, done.stdout + done.stderr


def _store(study: Path, name: str) -> list[dict]:
    return yaml.safe_load((study / "_data" / "corpus" / name).read_text(encoding="utf-8"))


def _counts(study: Path) -> dict[str, tuple[int, int]]:
    rows = _store(study, "summary.yml")[0]["document_counts"]
    return {row["Name"]: (row["n_units"], row["n_sentences"]) for row in rows}


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="session")
def finished(tmp_path_factory) -> Path:
    """One full run, which each test then copies."""
    copy = tmp_path_factory.mktemp("finished") / "study"
    shutil.copytree(ROOT, copy, ignore=BUILT)
    _run_ok(copy)
    return copy


@pytest.fixture
def study(finished: Path, tmp_path: Path) -> Path:
    return Path(shutil.copytree(finished, tmp_path / "study"))


def test_the_example_gives_the_expected_counts(study):
    assert _counts(study) == {
        "example_library": (3, 2),
        "example_bus": (2, 2),
        "example_garden": (2, 0),
    }


def test_a_later_stage_leaves_earlier_stores_unchanged(study):
    corpus = study / "_data" / "corpus"
    earlier = ["sources.yml", "constants.yml", "corpus_metadata.yml", "chunks.yml", "extracts.yml"]
    before = {name: _hash(corpus / name) for name in earlier}
    _run_ok(study, "--only", "03_summary")
    assert {name: _hash(corpus / name) for name in earlier} == before


def test_a_replaced_file_reaches_the_summary_without_refresh(study):
    # Not the first document, and fewer paragraphs than before. extracts.yml
    # keeps the row of the unit that has gone, but nothing downstream reads it.
    (study / "files" / "example_bus.txt").write_text(
        "The new bus route has stopped for the winter months.\n", encoding="utf-8"
    )
    _run_ok(study)
    assert _counts(study) == {
        "example_library": (3, 2),
        "example_bus": (1, 0),
        "example_garden": (2, 0),
    }
    assert len(_store(study, "chunks.yml")) == 6


def test_a_changed_setting_reaches_the_summary_without_refresh(study):
    path = study / "_data" / "02_extract" / "parameters.yml"
    path.write_text(path.read_text(encoding="utf-8").replace("- worried", "- sunflowers"), encoding="utf-8")
    _run_ok(study)
    assert _counts(study) == {
        "example_library": (3, 1),
        "example_bus": (2, 2),
        "example_garden": (2, 1),
    }


def test_running_again_repeats_no_per_unit_work(study):
    plan = _run(study, "--dry-run").stdout
    assert "_chunk: 0 of 3 row(s) to run" in plan
    assert "_extract: 0 of 7 row(s) to run" in plan


def test_a_missing_file_stops_the_run(study):
    (study / "files" / "example_bus.txt").unlink()
    assert _run(study).returncode != 0
