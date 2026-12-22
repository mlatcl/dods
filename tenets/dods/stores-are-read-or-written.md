---
id: "stores-are-read-or-written"
title: "A stage reads its inputs and writes its own outputs, never the same file"
status: "Active"
created: "2026-12-22"
last_reviewed: "2026-12-22"
review_frequency: "Annual"
conflicts_with: []
tags:
- tenet
- data-flow
- doa
- stores
---

# Project Tenet: Stores Are Read or Written, Never Both

## Tenet

**Description**: A DODS pipeline is a data-flow architecture. Every stage has inputs it only reads and outputs it only writes, and no file is ever both for the same stage. Static facts that a human supplies — source URLs, filenames, document kinds, corpus constants — live in input stores. Anything a stage computes or a reviewer edits — fetch status, hashes, retrieval dates, segment paths, corrected metadata — lives in that stage's output store. An output store holds only the fields the stage produces, keyed by the same index; it does not copy the input columns back out.

Each writable store has exactly one owning stage. A downstream stage that needs an upstream store reads it — through `inherit:` or a read-only sidecar key — and never declares it as `output`, `series`, `writedata`, `writeseries` or `cache`. In lynguine every one of those roles is written by `save_flows`, so declaring an upstream file under any of them silently rewrites it on save. When a stage appears to need to update an input, that is the signal to split the file: the static part stays as input, the updated part becomes a new output.

**Quote**: *"If a stage saves to it, no stage reads it as a fixed fact."*

**Examples**:
- `00_fetch` reads `sources.yml` (Name, source URL, filename, kind) and writes `corpus_metadata.yml` (status, bytes, sha256, retrieved, year, technology). Saving fetch results never touches `sources.yml`.
- A corpus-grain stage that needs document metadata reads `corpus_metadata.yml` through a read-only sidecar key such as `roster:`, not through `series:`.
- A corrected year entered by a reviewer at `00_fetch` lands in `corpus_metadata.yml` and reaches every later stage through inheritance, without any stage editing the source list.
- An architecture test asserts that, for every stage, the set of read stores and the set of written stores are disjoint, and that no file has two writers.

**Counter-examples**:
- A fetch stage whose `input` and `output` both point at `documents.yml`, so URLs and fetch status are mixed in one file that is loaded and rewritten on every save.
- Declaring `series: chunks.yml` in a downstream stage to "read" the chunk table, so that `save_flows` writes chunks back from the downstream view.
- An output store that duplicates every input column, so that a later edit to the input is shadowed by a stale copy in the output.
- Two stages that both write `codebook.parquet`, so the final content depends on which stage was saved last.
- A stage whose `cache` and `output` name the same file, so `save_cache_flows` and `save_flows` overwrite each other's columns.

**Conflicts**:
- **Convenience of one file**: A single YAML file that holds both URLs and fetch results is easier to eyeball. Resolution: the reviewer sees both anyway, because inheritance and joins on the shared index present them side by side; the split costs one extra file and removes a whole class of save-time corruption.
- **Correcting bad inputs**: Sometimes an input value really is wrong (a typo in a URL). Resolution: correct the input file by hand as a deliberate edit under version control, not through a stage save. Values a reviewer is expected to correct during review belong in an output store.
