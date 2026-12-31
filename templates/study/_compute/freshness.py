"""Record what a result was made from, and notice when that has changed."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from vongole.candidates import candidate
from vongole.registry import Spec


def _plain(value: Any) -> Any:
    """Convert numpy values, which stores can return, to plain Python ones."""
    return value.tolist() if hasattr(value, "tolist") else value


def fingerprint(value: Any, setting: Any = None) -> str:
    """Hash an input together with the setting that was applied to it."""
    text = json.dumps([_plain(value), _plain(setting)], sort_keys=True, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@candidate(
    "result_out_of_date",
    Spec(
        inputs={"made_from": "any", "value": "any", "setting": "any"},
        outputs="bool",
        effect="pure",
    ),
    note="Whether a stored result was made from a different input or setting.",
)
def result_out_of_date(made_from: Any = None, value: Any = None, setting: Any = None) -> bool:
    """True when there is no result, or it was made from something else."""
    return made_from != fingerprint(value, setting)
