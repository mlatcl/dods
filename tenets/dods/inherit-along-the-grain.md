---
id: "inherit-along-the-grain"
title: "Every stage inherits; a grain change names its key"
status: "Active"
created: "2026-12-22"
last_reviewed: "2026-12-27"
review_frequency: "Annual"
conflicts_with:
    - populate-unit-is-the-call
tags:
- tenet
- data-flow
- inheritance
- grain
---

# Project Tenet: Inherit Along the Grain

## Tenet

**Description**: The chain of stages is expressed in configuration, through `inherit:`. Every stage after the root inherits from its predecessor's config. Inheritance turns the parent's `output` into the child's `input`, the parent's `parameters` into the child's `constants`, and folds the parent's `series` into the child's input. Every saved output is therefore loaded by the next stage without anyone wiring it by hand, and an edit made upstream flows downstream on the next load.

When the parent's output changes grain — report to chunk, chunk to phrase, phrase to corpus — the child states how the key changes with `inherit.along`. `along: output` follows the parent's output grain, so an exploded store or a singleton `select:` row becomes the child's input. `along: {key: <fk>}` follows the output grain and looks coarser parent columns up through a foreign key, read-only. `along: input` stays on the parent's input grain and reads a singleton parent output as constants. Lynguine refuses a grain-changing inherit with no `along:`, so the morphism is always written down. Columns carried down an explode are listed in `explode.inherit`, and every listed column must exist at the parent grain. Corpus-level artefacts are computed through `column_args` into an output with `select:` and an explicit `index:`; nothing packs a tall table into one wide row. Parameter keys stay disjoint across an inheritance chain and from `constants.yml`, because an inherited parameter becomes a constant downstream and a duplicate key is ambiguous.

**Quote**: *"Same grain, inherit. New grain, inherit along the key."*

**Examples**:
- `01_chunk` inherits `00_fetch.md`, so it sees `sources.yml` plus `corpus_metadata.yml` at report grain; its exploded output `chunks.yml` carries `Name, filename, year, technology, doc_id` through `explode.inherit`.
- `02_extract` inherits `01_chunk.md` with `along: output`, so `chunks.yml` becomes its input at chunk grain. `02_embed` is at the same grain, inherits `02_extract.md` without `along:`, and explodes its phrases to `phrases.parquet` with `drop_incomplete: true`.
- `03_cluster` inherits `02_embed.md` with `along: output`, reads the tall phrase table, and writes one corpus row to `codebook.parquet` (`index: Name`, `select: corpus`) through `column_args`.
- `04_grain` inherits `03_cluster.md` with `along: output` and loads the one-row codebook without reading the phrase table; `05_shared` through `11_*` form a single same-grain chain from it.
- An architecture test lists the expected parent and `along:` of each stage, and fails if a stage hand-assembles its inputs with a `data:` block or declares `pack:`.

**Counter-examples**:
- Repeating the upstream store list in each stage's `data:` block, so that adding an output upstream requires editing every later stage and some of them are forgotten.
- Breaking the chain at a grain change with a fresh `input:` and `mapping: {}`, so the stage loses the parent's parameters as constants and its upstream link exists only in a reader's head.
- Packing a phrase table into one wide corpus row with `pack:` so the next stage can read it, when `column_args` into a `select:` output records the reduction directly.
- Listing `strategy` in `explode.inherit` when that column only exists in a cache, giving a missing-column warning and an empty field downstream.
- Defining `top_k` in both `03_cluster/parameters.yml` and `05_shared/parameters.yml`, so the downstream value silently competes with the inherited constant.

**Conflicts**:
- **Explicit over implicit**: Inheritance hides the full store list from a reader of a single stage. Resolution: the parent and its `along:` are named in the stage's frontmatter and the architecture test records the whole chain; a reader can follow it, and the explicit-but-repeated alternative drifts out of date.
- **Populate unit is the call**: Inheriting a corpus parent along output makes the child's inherited input a singleton, which is the right chain link and the wrong populate grain for a later per-unit call. Resolution: keep the inherit, and when the child's science is one call per unit, ignore that corpus input and declare the unit store. See [populate-unit-is-the-call](populate-unit-is-the-call.md).
