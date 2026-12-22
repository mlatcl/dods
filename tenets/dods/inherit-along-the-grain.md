---
id: "inherit-along-the-grain"
title: "Stages at the same grain inherit; grain transitions declare a fresh input"
status: "Active"
created: "2026-12-22"
last_reviewed: "2026-12-22"
review_frequency: "Annual"
conflicts_with: []
tags:
- tenet
- data-flow
- inheritance
- grain
---

# Project Tenet: Inherit Along the Grain

## Tenet

**Description**: The chain of stages is expressed in configuration, through `inherit:`. When a stage works at the same grain (the same index) as its predecessor, it inherits from that predecessor's config. Inheritance turns the parent's `output` into the child's `input`, the parent's `parameters` into the child's `constants`, and folds the parent's `series` into the child's input. Every saved output is therefore loaded by the next stage without anyone wiring it by hand, and an edit made upstream flows downstream on the next load.

Inheritance cannot cross a change of grain — report to chunk, chunk to corpus. The stage at a grain transition does not inherit. It declares its own `input` pointing at the store the previous grain exploded or packed into, with `mapping: {}` so that auto-mapping does not collide with columns of the new grain. Columns carried across the boundary are listed explicitly in `explode.inherit` (or the pack's equivalent), and every listed column must exist at the parent grain. Parameter keys stay disjoint across an inheritance chain and from `constants.yml`, because an inherited parameter becomes a constant downstream and a duplicate key is ambiguous.

**Quote**: *"Same grain, inherit. New grain, new input."*

**Examples**:
- `01_chunk` inherits `00_fetch.md`, so it sees `sources.yml` plus `corpus_metadata.yml` at report grain; its exploded output `chunks.yml` carries `Name, filename, year, technology, doc_id` through `explode.inherit`.
- `02_extract` works at chunk grain, so it does not inherit; it declares `input: chunks.yml` with `mapping: {}`. `02_embed` is again at chunk grain and inherits `02_extract.md`.
- `04_grain` through `11_*` are all corpus grain and form a single inheritance chain from `03_cluster.md`.
- An architecture test lists the expected parent of each stage, and fails if a stage hand-assembles its inputs with a `data:` block instead.

**Counter-examples**:
- Repeating the upstream store list in each stage's `data:` block, so that adding an output upstream requires editing every later stage and some of them are forgotten.
- Inheriting across a grain change, so that a corpus-grain stage receives a report-grain input and joins nonsense.
- Listing `strategy` in `explode.inherit` when that column only exists in a cache, giving a missing-column warning and an empty field downstream.
- Defining `top_k` in both `03_cluster/parameters.yml` and `05_shared/parameters.yml`, so the downstream value silently competes with the inherited constant.

**Conflicts**:
- **Explicit over implicit**: Inheritance hides the full store list from a reader of a single stage. Resolution: the parent is named in the stage's frontmatter and the architecture test records the whole chain; a reader can follow it, and the explicit-but-repeated alternative drifts out of date.
