---
layout: referia
permalink: /01_chunk/
# Stores
#   inherit     00_fetch.md                      (one row per document)
#   parameters  _data/01_chunk/parameters.yml
#   cache       _data/01_chunk/_chunk_cache.yml
#   output      _data/corpus/chunks.yml          (one row per unit)
referia_config_version: 2
title: "Split documents into units"
description: >
  Access. Split each document into paragraphs, one row per unit.
date: __DATE__
seq: 10

inherit:
  directory: .
  filename: 00_fetch.md
  ignore:
    - viewer
    - cache
    - display

# compute: below runs for every row only in an inline_list. In any other layout
# a run would mark the first row and miss the rest.
display:
  layout: inline_list

parameters:
  type: yaml
  directory: _data/01_chunk
  filename: parameters.yml
  index: index
  select: __STUDY__

cache:
  type: yaml
  directory: _data/01_chunk
  filename: _chunk_cache.yml
  index: Name
  columns:
    - units
    - chunked_from
    - refresh_chunk

output:
  type: yaml
  directory: _data/corpus
  filename: chunks.yml
  index: unit_id
  explode:
    field: units
    inherit:
      - Name
      - refresh_chunk
  columns:
    - unit_id
    - Name
    - text
    - refresh_chunk

viewer:
  - liquid: |
      **Access.** Units are paragraphs of at least {{ min_chunk_words }} words.

compute:
  # Runs on every load: marks a document whose file or settings have changed.
  - &chunk_state
    function: result_out_of_date
    field: refresh_chunk
    refresh: true
    row_args:
      made_from: chunked_from
      value: sha256
      setting: min_chunk_words

execute:
  - _chunk

review:
  - type: PopulateButton
    field: _chunk
    args:
      description: Split
      all: true
      once: true
      refresh_if: refresh_chunk
      batch: 20
      concurrency: 4
      target: units
      compute:
        - function: split_document
          field:
            - units
            - chunked_from
          refresh: true
          row_args:
            name: Name
            filename: filename
            sha256: sha256
            root: files_directory
            min_chunk_words: min_chunk_words
        - *chunk_state
  - type: Checkbox
    field: refresh_chunk
    args:
      description: Split again
  - type: SaveButton

checks:
  - name: units from an earlier file or setting
    store: _data/corpus/chunks.yml
    where: {refresh_chunk: true}
    measure: rows
    max: 0
    on_fail: stop
    source: every unit must come from the current file and settings
  - name: units without text
    store: _data/corpus/chunks.yml
    measure: missing
    column: text
    max: 0
    on_fail: stop
    source: every unit must carry text for the next stage
---

# Split documents into units

Each document becomes one row per paragraph.
