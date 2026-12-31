"""This study's own compute functions.

Each is declared with ``@candidate`` and is available to ``referia run`` and
``referia serve`` under ``--compute-profile development``.
"""

from _compute.access import record_source, split_document
from _compute.extract import count_by_document, extract_sentences
from _compute.freshness import result_out_of_date

__all__ = [
    "count_by_document",
    "extract_sentences",
    "record_source",
    "result_out_of_date",
    "split_document",
]
