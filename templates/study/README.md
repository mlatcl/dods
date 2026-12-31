# __STUDY__

__TITLE__. A [DODS](https://github.com/mlatcl/dods) study.

*Say here what the corpus is and what the study asks of it.*

## What is public, what is not

This repository holds the analysis: stages, settings, prompts and aggregate
results. The corpus, and any store that contains text from it, stays local.
`.gitignore` ignores everything in `files/` and `_data/corpus/` except the files
it names.

## Install

```bash
./install_and_run.sh --install-only
```

```bash
source .venv/bin/activate
```

## Run

A dry run shows the plan and changes nothing:

```bash
referia run --root . --compute-profile development --dry-run
```

```bash
referia run --root . --compute-profile development
```

| Stage | One row per | What it does |
|-------|-------------|--------------|
| `00_fetch` | document | Records each file and its hash |
| `01_chunk` | unit | Splits documents into paragraphs |
| `02_extract` | unit | Extracts sentences, one call per unit |
| `03_summary` | corpus | Counts the extracted sentences in each document |

[Running and checking a study](https://github.com/mlatcl/dods/blob/main/docs/running-a-study.md)
explains resuming, refreshing and checks.

## Make it your own

The study starts with three invented documents and a word-matching extract that
calls no model, so it runs without a key and costs nothing.

1. Put the documents in `files/` and list them in `_data/corpus/sources.yml`.
   Delete the examples, and their line in `.gitignore`.
2. Replace the functions in `_compute/extract.py`. A function that calls an LLM
   or another service declares `effect="external"`, so that a run asks first. Its
   key goes in `.env`, which git ignores.
3. Pass every setting that affects a result to both the function and
   `result_out_of_date`, so that a change marks the old results.
4. Set the `expect` in the check on `03_summary`, and add checks of your own.
5. Update `tests/test_pipeline.py` to match.

## Test

```bash
python -m pip install pytest
```

```bash
python -m pytest
```

`tests/test_dataflow_architecture.py` and `tenets/dods/` are copies from the
`dods` repository. Change them there.
