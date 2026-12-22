---
id: "configs-carry-the-flow"
title: "The stage configs carry the data flow; compute is pure"
status: "Active"
created: "2026-12-22"
last_reviewed: "2026-12-22"
review_frequency: "Annual"
conflicts_with: []
tags:
- tenet
- data-flow
- compute
- reproducibility
---

# Project Tenet: Configs Carry the Flow

## Tenet

**Description**: The only path data takes through a study is the one declared in the stage configs. Compute functions receive their data through `row_args`, `column_args` and constants resolved by referia, and they return values that referia writes to the declared output. They do not open files, they do not take file paths as arguments, and they do not write side files. Helper scripts that build or patch a store outside the stage chain ("bridge" scripts) are not part of the pipeline; if a store needs building, a stage builds it.

This matters because the reviewer and the agent both reason about the study from its configs. A path passed into a compute function, or a script that writes a store on the side, is a data flow the configs do not show: it is not reloaded on inheritance, it is not covered by the architecture test, and it breaks without warning when a file moves.

**Quote**: *"If the config does not say where the data came from, it did not come from anywhere."*

**Examples**:
- A seeding function receives `name` and `doc_id` through `row_args` and returns year and technology; referia writes them into `corpus_metadata.yml`.
- A corpus sensitivity analysis receives inherited `technologies` and `years` lists through `column_args` rather than re-reading `corpus_metadata.yml` from disk.
- An architecture test rejects any compute spec whose `args` include keys such as `metadata_path`, `chunks_path` or `output_path`.

**Counter-examples**:
- `scripts/build_documents_from_metadata.py`, run by hand to produce the store that the first stage reads.
- A compute function called with `metadata_path: _data/corpus/corpus_metadata.yml` that loads the file itself, bypassing whatever the stage's inheritance has already joined.
- A compute function that writes a JSON checkpoint next to the parquet store "to save time next run".

**Conflicts**:
- **Speed of one-off fixes**: A short script is the quickest way to repair a store once. Resolution: run it as a deliberate, committed migration and then delete it; ongoing behaviour belongs in a stage.
- **Large data**: Some inputs are too big to pass row by row. Resolution: declare them as a read-only store on the stage (a sidecar key or the stage input) and let referia resolve them; the compute function still receives data, not a path.
