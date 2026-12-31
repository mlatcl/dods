# DODS — Data Oriented Data Science

Generative AI technologies are having a significant affect on software development, disrupting our processes. But one area that is perhaps less talked about is its affect on data science. This is perhaps because the right way to do a data anlysis wasn't a settled area. 

With generative AI we can interact with a data analysis pipeline, rapidly introducing new validations and new explorations. But this can make the flow of the analysis difficult to decode. This is where DODS comes in. The approach is to build stages that operate at a higher conceptual level than a typical jupyter notebook cell might operate, but contain an individual task that can be understood and verified by a human analyst.

This initial approach is based on the  [referia](https://github.com/lawrennd/referia) system, initially built for human review of e.g. papers, cvs etc. This repository documents the philosophy of deployment for DODS. Particular studies on given corpora with given questions live in sibling `dods-*`
repos.

The approach is inspired by the groups work on data oriented architectures (which is how we end up with this slightly tautological name ... data oriented data science).

**Data-oriented architecture (DOA)** is how systems hold and move data.
**Data-oriented data science (DODS)** is the science we do on data that
already has that shape.

## What a study is

A DODS study is a directory of chained `_referia.yml` configurations that each carry out given data science tasks and feed each other. If followed in order the data science pipeline is reconstructed. Typically each stage saves to a store 
that hte next stage reads.

The domain researcher should be able to open a stage, read the experiment
in the paper’s words, change knobs for that stage’s "parameters", and
re-run. The pipeline then allows for rapid reconstruction of the experiment.

What sits where?

| Layer | Question | Where |
|-------|----------|--------|
| Approach | How do we analyse data that is already oriented? | this repo |
| Tool | How are stages, stores, and compute wired? | `lawrennd/referia` (and lynguine under it) |
| Study | What does *this* corpus say? | `mlatcl/dods-<topic>` |

## Naming

```
mlatcl/dods                  this repository
mlatcl/dods-ai-dialogue      chatbot vs workshop (elicitation formats)
lawrennd/dods-research-mail  research-opportunity email classifiers
mlatcl/dods-pub-dialogue     published UK public-dialogue reports (when moved)
lawrennd/referia             the reviewing / pipeline tool
```

A new study is `dods-<topic>`, copied from the reusable pipeline, not from
another study’s outputs.

## How a pipeline is organised

Access → Assess → Address stays the science split. Assess is work you can
do without the question in mind. Address is the experiment.

In referia that split is a chain of configs, not three Python modules. For example

1. Catalog files and segment them into units (`01_chunk`).
2. Extract short phrases and embed them, exploding to one row per phrase
   (`02_extract`, `02_embed`).
3. Reduce the phrase table to a single corpus-level codebook row and build
   a shared topic space (`03_cluster`, `04_grain`).
4. Answer the comparison (`05_distance` and any later address stages).

Every intermediate is a named store the config already declares: input,
cache, constants, parameters, or output. Sidecar checkpoint directories
and “if the notebook was already run, skip” are not how state is kept.

In given referia configurations, writable knobs live beside the stage, in `parameters.yml`. Frozen corpus
facts live in `info/constants.yml`. The key idea is each stage can operate independently, save in one stage does not rewrite
another.

Importantly, personal information stays out of the repo. It documents the analysis only. But information that the analyst used to process, for example LLM prompts, parameters, and aggregate tables can go in.

## Data-flow rules

A study is a data-flow architecture, and the configs are the only record
of how data moves. The rules below are stated in full, with examples and
counter-examples, in [`tenets/dods/`](tenets/dods/). Copy that directory
into a study's `tenets/` so that VibeSafe exposes the rules to coding
agents working on the study.

1. **A stage never reads and writes the same file.** Static inputs (source
   URLs, filenames, kinds) live in one store; everything the stage computes
   or a reviewer edits (fetch status, hashes, corrected metadata) lives in
   that stage's own output store. If a stage seems to need to update its
   input, split the file. See
   [stores-are-read-or-written](tenets/dods/stores-are-read-or-written.md).
2. **Each writable store has one owning stage.** `output`, `series`,
   `writedata`, `writeseries` and `cache` are all written by `save_flows`.
   Never declare an upstream file under any of them to read it; use
   `inherit:` or a read-only sidecar key (`chunks:`, `roster:`, …).
3. **Every stage inherits; a grain change names its key.** Every stage
   after the root uses `inherit:`, so the parent's output becomes its input
   and the parent's parameters become its constants. When the parent's
   output sits at a new grain (exploded to finer rows, or reduced to one
   row with `output.select`), the child sets `inherit.along` to say how
   the key changes: `output` to follow the parent's output grain,
   `{key: <fk>}` to follow it and look coarser columns up by foreign key,
   or `input` to stay on the parent's input grain and read a singleton
   output as constants. Carried columns are listed in `explode.inherit`.
   Corpus-level artefacts come from `column_args` writing to an output with
   `select:`, not from `pack:`. No hand-assembled `data:` blocks. See
   [inherit-along-the-grain](tenets/dods/inherit-along-the-grain.md).
4. **Parameters are disjoint** from `constants.yml` and from every ancestor's
   parameters, because inherited parameters become constants.
5. **Compute receives data, not paths.** Compute functions take values
   through `row_args` and `column_args` and return values; they do not open
   or write files. No bridge scripts that build stores outside the chain.
   See [configs-carry-the-flow](tenets/dods/configs-carry-the-flow.md).
6. **The populate row is the unit of work.** One call per unit runs at that
   unit's grain, with PopulateButton `all`, `batch`, and `concurrency`, and
   a cache keyed by the unit. `grain: corpus` is only for a reduction that
   reads whole columns and writes a singleton; the runner then visits one
   row, so batch keys cannot iterate units. Inheriting a corpus parent along
   output keeps the run chain; a later per-unit stage ignores that singleton
   input and declares the unit store. See
   [populate-unit-is-the-call](tenets/dods/populate-unit-is-the-call.md).
7. **A stage says what a run does.** Every stage with a PopulateButton
   declares `execute:`, naming the buttons `referia run` presses. A stage
   worked only by hand declares `execute: []`. Without the key, a run opens
   and saves the stage, computes nothing and still succeeds. See
   [Running and checking a study](docs/running-a-study.md).
8. **Filled is not current.** A stored result is current only while the
   input, settings and code that made it are unchanged. Keep what each
   result was made from, mark the rows that no longer match, and check that
   none are left. See
   [filled-is-not-current](tenets/dods/filled-is-not-current.md).

[`templates/tests/test_dataflow_architecture.py`](templates/tests/test_dataflow_architecture.py)
checks rules 1–7 statically for every `NN_*.md` stage. Copy it into the
study's `tests/` and keep it passing. Each study should also add an
end-to-end test that runs every stage through `save_flows` from clean
inputs and asserts that upstream stores are byte-identical afterwards; that
test depends on the corpus, so it lives in the study.

Rule 8 depends on the stores, so each study covers it with `checks:` on its
stages.

## Running a study

- [Running and checking a study](docs/running-a-study.md): `referia run`,
  resuming, refreshing after a change, `checks:`, and finding out how a
  result was made.
- [Testing a finding across analysis choices](docs/multiverse.md): the
  primary run, variants, and gathering them to see whether each finding holds.

## Starting a study

```bash
./new-study dods-topic "Title of the study"
```

This creates `dods-topic` beside this repository, with the current tenets and
architecture test. The new study has four stages that run straight away, on three
invented documents and with no API key: recording the corpus, splitting it into
units, a call per unit, and a reduction to one row. Its README says what to
replace. The source is in [`templates/study/`](templates/study/).

## Related

- referia [REQ-0010](https://github.com/lawrennd/referia/blob/main/requirements/req0010_dialogue-pipeline-in-referia.md): analysis runs from chained referia configs with named stores
- Fynesse: Access → Assess → Address (assess without the question)
- DOA: data-oriented architecture — the systems counterpart, not this repo
- [VibeSafe](https://github.com/lawrennd/vibesafe)
