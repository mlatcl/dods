---
id: "filled-is-not-current"
title: "A stored result is current only while what made it is unchanged"
status: "Active"
created: "2026-12-31"
last_reviewed: "2026-12-31"
review_frequency: "Annual"
conflicts_with:
    - populate-unit-is-the-call
tags:
    - tenet
    - data-flow
    - freshness
    - reproducibility
---

# Project Tenet: Filled Is Not Current

## Tenet

**Description**: Populate skips rows that already hold a result. That is what lets a run resume, and what stops it paying twice for the same LLM call. But a filled row only shows that a result was made once. It does not show that the result came from the input, settings or code the study has now. A stage whose input can change therefore keeps enough beside each result to tell the difference: the hash of the file a unit was read from, or the input text the call was given. When they no longer match, the stage marks the row for refresh, and a check stops the run if any marked row is left.

A unit's identifier is not evidence that its content is the same. Identifiers are often positions, such as the sixth chunk of a report, so a replaced file gives new text to an old identifier. An empty input is also a change: a unit that had phrases and now has none needs its old result removed, not skipped.

The same holds for a stage that gathers other results. It says which results it expected, which it found and which are out of date, and it gives no summary while any are missing or stale.

This matters because a stale result looks exactly like a good one. The run completes, the row counts are plausible, and the next stage reads a mixture of two analyses.

**Quote**: *"Filled says it ran once; current says it would come out the same."*

**Examples**:
- `01_chunk` stores the hash of the source file with each unit, segments a report again when its file changes, and has a check that stops the run if any unit comes from another version of the file.
- `02_embed` keeps the phrases it was given separate from the phrases it embedded, marks a unit for refresh when they differ, and has a check that no marked unit remains.
- A stage that explodes embedded phrases drops those the current extraction no longer has.
- A gather stage reads the state of every variant, lists the missing and out-of-date ones, and withholds its verdict until all are current.
- A corpus reduction is rerun with `--refresh` whenever any unit beneath it has changed.

**Counter-examples**:
- Replacing a PDF under the same filename and rerunning without a hash check, so every later stage analyses the old text.
- Matching old extracts to new chunks by `unit_id` alone.
- Using `skip_empty` on a stage with stored results and nothing to clear a result whose input has become empty.
- Writing an embedding back into the field that holds the phrases, so a changed phrase list can never reach the stage.
- A gather that reports "complete" because every branch it found was good, without knowing how many there should be.
- Editing a compute function and relying on the study's status to report the old results as out of date.

**Conflicts**:
- **The populate row is the unit of work**: Skipping filled rows is what makes per-unit runs cheap to resume. Resolution: keep skipping, and use `refresh_if` with a per-row comparison so that only the units that changed run again. Use `--refresh` for reductions, which depend on the whole corpus.
- **Cost of rerunning**: Refreshing everything is always safe but may repeat thousands of paid calls. Resolution: record what each result was made from, so that the refresh can be limited to the rows that need it.
