---
layout: referia
permalink: /
referia_config_version: 2
title: "__TITLE__"
description: >
  The stages of the study, in order.
date: __DATE__

display:
  layout: inline_list
  filter_defaults:
    _sort: seq:asc

input:
  type: markdown_directory
  index: configPath
  source:
    - directory: .
      glob: "[0-9][0-9]_*.md"
      recursive: false
      include_start_directory: true
  fields:
    - title
    - description
    - date
    - seq
    - referia_config_version
    - permalink
  store_fields:
    directory: sourceDirectory
    filename: sourceFile
    root: sourceRoot
  compute:
    - field: configPath
      function: render_liquid
      args:
        template: >-
          {% if sourceDirectory == "." %}{{ sourceFile }}{% else %}{{ sourceDirectory }}/{{ sourceFile }}{% endif %}
      row_args:
        sourceDirectory: sourceDirectory
        sourceFile: sourceFile
    - field: config_url
      function: render_liquid
      args:
        template: "{{ permalink }}"
      row_args:
        permalink: permalink

output:
  type: yaml
  index: configPath
  filename: _listing_scores.yml
  directory: .
  columns:
    - complete

review:
  - type: Checkbox
    field: complete
    default: false
    args:
      description: Done
  - type: SaveButton

sort:
  - field: seq
    order: asc
---

# __TITLE__

Open the stages in order. Shared stores live under `_data/corpus/`.
