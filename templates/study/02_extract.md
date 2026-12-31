---
layout: referia
permalink: /02_extract/
# Stores
#   inherit     01_chunk.md along output         (one row per unit)
#   parameters  _data/02_extract/parameters.yml
#   output      _data/corpus/extracts.yml
#
# The pattern for a call per unit. The example compute matches words, so it is
# free to run. To call an LLM, replace extract_sentences in _compute/extract.py
# and give its Spec effect="external", so that a run asks before spending money.
referia_config_version: 2
title: "Extract sentences"
description: >
  Address. Extract the sentences that contain a chosen word, one call per unit.
date: __DATE__
seq: 20

inherit:
  directory: .
  filename: 01_chunk.md
  along: output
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
  directory: _data/02_extract
  filename: parameters.yml
  index: index
  select: __STUDY__

output:
  type: yaml
  directory: _data/corpus
  filename: extracts.yml
  index: unit_id
  columns:
    - sentences
    - n_sentences
    - extracted_from
    - refresh_extract

viewer:
  - liquid: |
      > {{ text }}

      **Address.** Sentences extracted: {{ n_sentences | default: "not run" }}.

compute:
  # Marks a unit whose text or settings have changed since it was extracted.
  - &extract_state
    function: result_out_of_date
    field: refresh_extract
    refresh: true
    row_args:
      made_from: extracted_from
      value: text
      setting: match_words

execute:
  - _extract

review:
  - type: PopulateButton
    field: _extract
    args:
      description: Extract
      all: true
      once: true
      refresh_if: refresh_extract
      batch: 20
      concurrency: 4
      target: extracted_from
      compute:
        - function: extract_sentences
          field:
            - sentences
            - n_sentences
            - extracted_from
          refresh: true
          row_args:
            text: text
            match_words: match_words
        - *extract_state
  - type: Checkbox
    field: refresh_extract
    args:
      description: Extract again
  - type: SaveButton

checks:
  - name: units to extract again
    store: _data/corpus/extracts.yml
    where: {refresh_extract: true}
    measure: rows
    max: 0
    on_fail: stop
    source: every extract must come from the current text and settings
---

# Extract sentences

One call per unit, so a run can stop, resume and rerun only what has changed.
