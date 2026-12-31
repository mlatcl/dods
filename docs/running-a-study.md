# Running and checking a study

A study is run with `referia run`, which opens each stage in order, presses the
buttons the stage lists under `execute:`, saves, checks the result and moves on.
This page covers how a stage declares what runs, how to run a study, and how to
tell whether the results can be relied on. Options are those of referia 0.2.0;
`referia run --help` is the full list.

## Declare what a run does

```yaml
execute:
  - _extract_concern
  - _extract_benefit
```

Each entry names a `PopulateButton` in the stage's own `review:`. The button
stays the only definition of the compute, so the page and the command line do
the same work. `execute:` is never inherited.

A stage without `execute:` is opened and saved, and nothing is computed. This is
easy to miss, because the run still succeeds. So every stage with a
`PopulateButton` declares `execute:`, and a stage that should only be worked by
hand says so with an empty list:

```yaml
# Downloads the corpus, so it is only run from the page.
execute: []
```

Leave "Refresh all" buttons out of the list. A run refreshes with `--refresh`.

## Run

Start with a dry run. It lists the stages, the buttons and how many rows each
would run, and calls nothing:

```bash
referia run --root . --from 01_chunk --to 08_temporal --dry-run
```

Then run the same command without `--dry-run`. A run that makes external calls
asks first, unless `--yes` is given. A study that keeps its compute functions in
`_compute/` also needs `--compute-profile development`.

| To | Use |
|----|-----|
| Run part of the chain | `--from STAGE`, `--to STAGE`, or `--only STAGE` |
| Rerun rows that already have results | `--refresh` |
| Carry on past failed rows, and list them | `--allow-partial` |
| Stop and keep the finished rows | `referia stop --root .` |
| Stop at once and lose the current batch | `referia stop --root . --now` |

Without `--from`, a run starts at the first stage that lists a button. Stages
before the start are not run, so they must already have saved output.

**Resuming.** Run the same command again. Rows with a result are skipped, so
only the remaining ones are run. This works only where the populate row is the
unit of work; see
[populate-unit-is-the-call](../tenets/dods/populate-unit-is-the-call.md).

**After a change.** Filled rows are kept even when a parameter has changed, so a
change needs `--refresh` from the first stage it affects. `--refresh` reruns
every row in range, including paid calls. Where only some units have changed,
split the run: the per-unit stages without `--refresh`, so that only new or
marked units run, then the corpus reductions with it.

```bash
referia run --root . --from 01_chunk --to 02_embed
```

```bash
referia run --root . --from 03_cluster --to 08_temporal --refresh
```

The first of these relies on the per-unit stages marking the units that have
changed; see [filled-is-not-current](../tenets/dods/filled-is-not-current.md).
A stage that works out its marks in a top-level `compute:` needs
`display: {layout: inline_list}`. In any other layout a run computes the mark for
the first row only, and the rest keep their old results without a warning.

## Check the result of each stage

`checks:` sets limits on a stage's own saved stores. They run after the stage
saves and before the next one opens. Like `execute:`, they are not inherited.

```yaml
checks:
  - name: phrases without embedding
    store: _data/corpus/phrases.parquet
    measure: missing
    column: embedding
    max: 0
    on_fail: stop
    source: a missing embedding means the call failed for that phrase

  - name: concern phrases
    store: _data/corpus/phrases.parquet
    where: {kind: concern}
    measure: rows
    expect: 19384
    tolerance: 0.2
    on_fail: stop
    source: "write-up, Table 1 (retained phrases)"
```

- `measure` is `rows`, `missing`, `distinct`, `min`, `max`, `value` or `items`.
- The limit is `expect` (with `tolerance`), `min`, `max`, or `max_change`, which
  compares with the last accepted run.
- `on_fail` is `warn` unless it is set to `stop`.

Useful checks to start from:

- **Nothing missing:** no unit without text, no phrase without an embedding.
- **Nothing stale:** no unit from a superseded file, no row still marked for
  refresh.
- **The expected size:** counts of documents, units and clusters. Give the
  `source` of every expected value, so a reader can tell a published figure from
  a guess.

`expect` and `max_change` catch different faults. `max_change` finds a sudden
change, but passes a pipeline that has been wrong from the start. `expect`
finds that, if its value comes from outside the pipeline.

Make sure a check reads a column that the stage's `execute:` list writes. A
check on any other column measures nothing, or an old value.

### When a check fails

A failure is a reason to look, not proof of an error. If the result is right,
accept it and say why:

```bash
referia run --root . --from 03_cluster --accept "concern phrases: five reports added"
```

The reason is kept in the run record. If the same check needs accepting every
time, its expected value is out of date: change `expect` and `source` together.

## See what was done

| Question | Where |
|----------|-------|
| Which stages have results, and which variants are out of date? | `referia status --root .` |
| Which settings made these values? | `referia provenance --root . STAGE` |
| What did a run do, and with which versions? | `_runs/<run_id>/run.yml` |
| What changed since an earlier run? | `referia snapshot --root . diff NAME` |

A run copies the stores it is about to replace into `_snapshots/` first, and
keeps the newest five copies. Take a named snapshot before a large change; those
are kept until they are removed by hand.

`_runs/`, `_snapshots/`, `_variants/` and `.referia-run/` can hold study text.
Add all four to the study's `.gitignore` before the first run, and exclude
`_runs` and `_snapshots` from the site build in `_config.yml`.

### What the status does not cover

- Whether the primary run is up to date. Its stages show `saved`, which means
  there is a result, not that it is current. Only variants are compared with what
  they were made from. In the primary run, the stage checks have to do this.
- Changes to a study's own code. Editing a function in `_compute/`, or a helper
  it imports, does not mark earlier results as out of date. Rerun the stages
  that use it with `--refresh`.
- Rows whose input has become empty. `skip_empty` leaves their old result in
  place, even with `--refresh`, so the stage or the one after it must drop them.

An interrupted write can also leave a store empty. Prefer `referia stop` to
Ctrl-C, and keep the snapshots.
