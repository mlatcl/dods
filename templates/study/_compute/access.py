"""Access: the only functions here that open the corpus files."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from vongole.candidates import candidate
from vongole.registry import Spec

from _compute.freshness import fingerprint

STUDY_ROOT = Path(__file__).resolve().parents[1]


def _corpus_file(root: str, filename: str) -> Path:
    folder = (STUDY_ROOT / root).resolve()
    path = (folder / filename).resolve()
    if not path.is_relative_to(folder):
        raise ValueError(f"{filename!r} is outside {root}/")
    return path


@candidate(
    "record_source",
    Spec(
        inputs={"filename": "str", "root": "str"},
        outputs={"status": "str", "bytes": "int", "sha256": "str"},
        effect="read-io",
    ),
    note="Whether a document is present, with its size and hash.",
)
def record_source(filename: str, root: str = "files") -> dict[str, Any]:
    path = _corpus_file(root, filename)
    if not path.is_file():
        return {"status": "missing", "bytes": 0, "sha256": ""}
    data = path.read_bytes()
    return {
        "status": "present",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


@candidate(
    "split_document",
    Spec(
        inputs={
            "name": "str",
            "filename": "str",
            "sha256": "str",
            "root": "str",
            "min_chunk_words": "int",
        },
        outputs={"units": "sequence", "chunked_from": "str"},
        effect="read-io",
    ),
    note="One unit per paragraph, leaving out paragraphs shorter than the minimum.",
)
def split_document(
    name: str,
    filename: str,
    sha256: str,
    root: str = "files",
    min_chunk_words: int = 5,
) -> dict[str, Any]:
    data = _corpus_file(root, filename).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"{filename} has changed since 00_fetch recorded it; run 00_fetch again")
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", data.decode("utf-8"))]
    kept = [p for p in paragraphs if len(p.split()) >= min_chunk_words]
    units = [
        {"unit_id": f"{name}::{number:04d}", "text": text}
        for number, text in enumerate(kept, start=1)
    ]
    return {"units": units, "chunked_from": fingerprint(sha256, min_chunk_words)}
