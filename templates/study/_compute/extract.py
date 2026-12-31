"""The example analysis. Replace these with the study's own functions."""

from __future__ import annotations

import re
from typing import Any

from vongole.candidates import candidate
from vongole.registry import Spec

from _compute.freshness import fingerprint


@candidate(
    "extract_sentences",
    Spec(
        inputs={"text": "str", "match_words": "any"},
        outputs={"sentences": "sequence", "n_sentences": "int", "extracted_from": "str"},
        effect="pure",
    ),
    note="Example only: sentences containing one of the words. No model is called.",
)
def extract_sentences(text: str, match_words: Any = ()) -> dict[str, Any]:
    words = {str(word).lower() for word in match_words}
    sentences = [
        sentence
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if words & set(re.findall(r"\w+", sentence.lower()))
    ]
    return {
        "sentences": sentences,
        "n_sentences": len(sentences),
        "extracted_from": fingerprint(text, match_words),
    }


@candidate(
    "count_by_document",
    Spec(
        inputs={"names": "sequence", "counts": "sequence"},
        outputs={"document_counts": "sequence", "n_documents": "int", "n_units": "int"},
        effect="pure",
        arg_modes=("column_args",),
    ),
    note="Extracted sentences and units in each document.",
)
def count_by_document(names: Any, counts: Any) -> dict[str, Any]:
    names, counts = list(names), list(counts)
    totals: dict[str, dict[str, Any]] = {}
    for name, count in zip(names, counts, strict=True):
        row = totals.setdefault(str(name), {"Name": str(name), "n_units": 0, "n_sentences": 0})
        row["n_units"] += 1
        row["n_sentences"] += int(count)
    return {
        "document_counts": list(totals.values()),
        "n_documents": len(totals),
        "n_units": len(names),
    }
