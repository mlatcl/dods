# Testing a finding across analysis choices

Most analyses involve choices that could reasonably have gone another way: the
prompt, the number of clusters, the baseline. A multiverse analysis runs the
alternatives and asks whether each finding still holds. In a DODS study the
alternatives are declared in files, like the rest of the pipeline.

[`dods-pub-dialogue`](https://github.com/mlatcl/dods-pub-dialogue) is the worked
example: `10_arms`, `10_multiverse` and `_data/10_multiverse/`.

## One primary run

One set of choices is the primary analysis, and the headline findings come from
it. The other branches test those findings. They do not replace them, and a
branch does not become the primary because its results are more convenient.

## Separate the costly choices from the cheap ones

| Kind of choice | Example | How it is run |
|----------------|---------|---------------|
| Costly: later stages must be rerun | Prompt, number of clusters | A variant, in its own folder |
| Cheap: a recalculation from saved stores | Baseline, threshold | An arms stage, inside every branch |

**Variants** are written out one by one, so the cost can be seen in the file:

```yaml
# _data/10_multiverse/variants.yml
- name: k60
  set: {03_cluster: {n_vq: 60}}
- name: prompt_b_k60
  set:
    02_extract: {prompt_variant: B_broader}
    03_cluster: {n_vq: 60}
```

Referia builds each one in `_variants/<name>/`. Stores from before the first
changed stage are shared with the primary run, and later ones belong to the
variant. Changing the number of clusters therefore does not repeat the extraction.

```bash
referia run --root . --all-variants --to 10_arms --dry-run
```

**The arms stage** runs in the primary and in every variant. It calculates each
combination of the cheap choices and writes one row per result.

Every declared choice must change the result. Before running the grid, change
each parameter in turn and confirm that the output changes.

## State the findings first

Write the findings and the rule for each one before running the variants, so
that they are not chosen to suit the results:

```yaml
# _data/10_multiverse/findings.yml
- id: concern_cross_cutting
  statement: Most concern clusters are cross-cutting
  outcome: cross_cutting
  kind: concern
  measure: cross_cutting_fraction
  holds_if: {op: gt, value: 0.5}
  primary_value: 0.6133
```

When the primary run changes, restate the findings from it before rerunning the
variants.

## Gather once

The gather stage reads the arms from every branch and evaluates each finding. It
differs from other stages in three ways:

- It is marked `variants: primary_only`, so that variants do not gather over
  themselves. Mark other checks that belong only to the primary run the same way.
- It does not inherit. It declares the branches' stores as its input, with
  `mapping: {}`, and gets one row per branch.
- Its button sets `skip_filled: false`. Its inputs belong to other branches, so
  a filled result says nothing about whether they have changed.

It also needs the state of each variant, which referia supplies through
`variant_statuses`. A small compute reads that state, and the gather receives it
as data.

**Incomplete means no verdict.** The gather compares the branches it found with
those declared. If any is missing or out of date it lists the problems and gives
no summary. Add checks on the number of branches and results.

**Match by content, not by name.** Clusters and lenses are named afresh in each
branch, so match them to the primary run's by the similarity of their centroids,
with a declared minimum. A theme with no match makes the finding "not found" in
that branch, which is different from the finding being reversed.

## Report what was tested

- **Count distinct results, not configurations.** A choice that cannot affect an
  outcome only repeats its results. If a threshold never reaches the fingerprint,
  three thresholds do not make three times the evidence.
- **Count separately for each outcome,** since different choices affect each one.
- **Do not read the shares as probabilities.** The branches use the same data and
  are not independent. "Holds in 95% of results" describes robustness to these
  choices.
- **Say which choices were not varied,** and which combinations were left out.
