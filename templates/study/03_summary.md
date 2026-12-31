---
layout: referia
permalink: /03_summary/
# Stores
#   inherit     02_extract.md                    (one row per unit)
#   output      _data/corpus/summary.yml         (one row for the corpus)
#
# The pattern for a reduction: grain: corpus reads whole columns and writes one
# row. It never loops over units to make external calls.
referia_config_version: 2
title: "Summarise by document"
description: >
  Address. Count the extracted sentences in each document.
date: __DATE__
seq: 30

inherit:
  directory: .
  filename: 02_extract.md
  ignore:
    - viewer
    - cache
    - display

output:
  type: yaml
  directory: _data/corpus
  filename: summary.yml
  index: index
  select: corpus
  columns:
    - document_counts
    - n_documents
    - n_units

viewer:
  - liquid: |
      **Address.** {{ n_units }} units in {{ n_documents }} documents.

      {% for row in document_counts %}
      - {{ row.Name }}: {{ row.n_sentences }} sentences in {{ row.n_units }} units
      {% endfor %}

execute:
  - _summarise

review:
  - type: PopulateButton
    field: _summarise
    args:
      description: Summarise
      grain: corpus
      # Depends on every unit, so a filled result says nothing about whether
      # it is current. If a reduction is costly, remove this and use --refresh.
      skip_filled: false
      target: document_counts
      compute:
        function: count_by_document
        field:
          - document_counts
          - n_documents
          - n_units
        refresh: true
        column_args:
          names: Name
          counts: n_sentences
  - type: SaveButton

checks:
  - name: documents summarised
    store: _data/corpus/summary.yml
    measure: value
    column: n_documents
    expect: 3
    on_fail: stop
    source: the three example documents in sources.yml
---

# Summarise by document

One row for the whole corpus.
