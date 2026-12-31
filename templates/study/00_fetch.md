---
layout: referia
permalink: /00_fetch/
# Stores
#   constants   _data/corpus/constants.yml
#   input       _data/corpus/sources.yml          (edited by hand)
#   output      _data/corpus/corpus_metadata.yml
referia_config_version: 2
title: "Record the corpus"
description: >
  Access. Record which documents are present, and the hash of each file.
date: __DATE__
seq: 0

display:
  layout: inline_list

constants:
  type: yaml
  directory: _data/corpus
  filename: constants.yml
  index: index
  select: __STUDY__

input:
  type: yaml
  directory: _data/corpus
  filename: sources.yml
  index: Name
  mapping: {}

output:
  type: yaml
  directory: _data/corpus
  filename: corpus_metadata.yml
  index: Name
  columns:
    - status
    - bytes
    - sha256

viewer:
  - liquid: |
      **Access.** {{ title }} (`{{ filename }}`): {{ status | default: "not recorded" }}.

execute:
  - _record

review:
  - type: PopulateButton
    field: _record
    args:
      description: Record
      all: true
      batch: 50
      concurrency: 4
      # Cheap, and a file can be replaced under the same name, so always rerun.
      skip_filled: false
      target: status
      compute:
        function: record_source
        field:
          - status
          - bytes
          - sha256
        refresh: true
        row_args:
          filename: filename
          root: files_directory
  - type: SaveButton

checks:
  - name: documents not found
    store: _data/corpus/corpus_metadata.yml
    where: {status: missing}
    measure: rows
    max: 0
    on_fail: stop
    source: every document in sources.yml must be in files/
---

# Record the corpus

Reads the list of documents and records the state of each file.
