---
id: "populate-unit-is-the-call"
title: "The populate row is the unit of work; corpus grain reduces"
status: "Active"
created: "2026-12-27"
last_reviewed: "2026-12-27"
review_frequency: "Annual"
conflicts_with:
    - inherit-along-the-grain
tags:
    - tenet
    - data-flow
    - grain
    - populate
    - llm
---

# Project Tenet: Populate Unit Is the Call

## Tenet

**Description**: Referia populate batches, flushes, skips filled rows, and stops after the current batch on the rows of the stage. The grain of those rows is therefore the unit of work. When the science is one call per unit — one extract per section, one embedding per phrase, one linked evaluation per interview — that unit is the stage input, the cache key, and the PopulateButton row. The button declares `all`, `batch`, and `concurrency`. Compute receives that one unit through `row_args` and returns that unit's result.

`args.grain: corpus` marks a reduction: the compute reads whole columns and writes a singleton. The runner then visits the first row only, so `batch` and `concurrency` have nothing to iterate. Corpus grain belongs on clustering, share tables, quote picking, coverage counts, and validation scores. It does not belong on a stage whose work is a loop of external calls.

Inheritance keeps the linear `referia run` chain. Following a corpus parent along output does not make the child's work a corpus reduction. When the next science step is per unit, the child re-enters that unit grain: it ignores the inherited singleton input, declares the unit store, and keys the cache by that unit.

This matters because a corpus button that loops units inside one compute hides those units from populate. Stop then cannot flush finished units, resume cannot skip filled units, and concurrency cannot overlap the calls. The configs still show one stage, so the architecture looks complete while the batch system never sees the work.

**Quote**: *"Corpus grain reduces; the populate row is the unit of work."*

**Examples**:
- `02_extract` inherits section units, keys its cache by `unit_id`, and runs each LLM extract with `all: true`, `batch`, and `concurrency`.
- `02_embed` stays at the same unit grain and embeds phrases with the same populate batch keys.
- A later interview-level LLM stage inherits the previous corpus stage along output so the run chain stays linear, then ignores that corpus input and declares a series of units by the unit key.
- `04_compare`, quote picking, and a corpus validation score keep `grain: corpus`, because each compute reads whole columns and writes one singleton row.
- An architecture test rejects a corpus-grain button that also declares `all`, `batch`, or `concurrency`, and rejects an `all: true` button that omits `batch` or `concurrency` or sets `grain: corpus`.

**Counter-examples**:
- Wiring a per-interview LLM stage like the corpus reductions after it, with `grain: corpus` and a compute that groups every unit and calls the API in an internal loop.
- Adding `batch` and `concurrency` to that corpus button and expecting populate to iterate units. The runner has already truncated the stage to one row.
- Passing every unit's columns through `store_args` into one compute so the stage input can stay a corpus singleton.
- Copying a later reduction stage as the template for a later LLM stage, because both sit after a corpus output in the inherit chain.
- Keying a per-unit cache by the corpus singleton name, so skip-filled and resume cannot see an individual unit.

**Conflicts**:
- **Inherit along the grain**: A linear inherit from a corpus parent makes the child's inherited input a singleton. Resolution: keep the inherit for run order, ignore that input when the child's science is per unit, and declare the unit store as the child's own input. The inherit tenet still names every grain change; this tenet names the populate unit of work.
- **Corpus reductions after a per-unit stage**: A later score or share table needs whole columns. Resolution: that later stage inherits the per-unit output along output, ignores the per-unit cache, and sets `grain: corpus` on its own reduction button.
