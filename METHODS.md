# What the reproduction checks

## Population and time

This is a within-region, fixed-archive time experiment. The two components have different meanings. North China Plain (NCP) uses monthly vertical displacement estimates with an assumed month-end availability date. Marand uses descending line-of-sight observations, assumed positive toward the sensor. Neither series identifies physical causes.

| Source | Training | Development | Previously evaluated later origins |
|---|---|---|---|
| NCP | Sep 30 each year, 2017 through 2020 | 2021-09-30 and 2022-09-30 | 2023-09-30 and 2024-09-30 |
| Marand | 2018-02-28 and 2019-02-23 | 2020-03-01 and 2021-02-24 | 2022-02-19 and 2023-02-14 |

The schedule in [protocol.json](insar_stformer/protocol.json) is the original design, including the original disabled switches. It is read as an immutable specification. In this release, only the protocol identifier, the two provenance labels and the corresponding protocol digest in each reference envelope reflect the project name. The original design, calendars, product versions, evaluation records and decision rule are unchanged. [products.json](insar_stformer/products.json) contains the two fixed product records. Only the two original files listed in [SOURCES.md](SOURCES.md) are fetched. Metadata for related sidecars documents provenance. No quality or ancillary predictor is used.

Eight preceding 90-day increments predict four consecutive 90-day changes. Define history and label eligibility separately. From the first left support through the final right support, every native observation must be finite even if it is not used in interpolation. Marand also requires every adjacent gap flag in the span to equal zero. NCP has no such flag layer here and uses zero placeholders. The Marand February 2022 window checks 106 history epochs and 30 target epochs. Only 9 and 7 respectively participate in endpoint interpolation. A missing target-only interior value removes supervision, never the row from its already fixed historical cohort. An exact observation does not require a later sample. Valid zeros survive. No interval may exceed 90 days. A label is mature at the last native observation needed for interpolation. NCP's last two targets require right support six and five days beyond their nominal end. The analysis assumes zero additional release delay. These are retrospective reconstructed products. Future information in upstream processing cannot be ruled out.

The program uses zero-based half-open core slices [516,655) × [389,528) for NCP and [28,128) × [136,236) for Marand. It excludes the registered spatial reserves. Only approved core values and adjacent HDF gap slices enter the analysis. The original containers, archive hashes and compressed blocks cover a broader area. This is logical subsetting, with no claim of physical byte isolation.

## Fit and forecast

1. The driver issues chronological training histories and their corresponding mature targets. IDs, scaling, neighborhood graphs and 25 × 25 native pixel blocks derive from complete histories before future availability is known. Missing target rows remain predicted. A training target mean uses supervised rows only. Residual supervision uses forward forecasts from earlier mature origins.
2. Each region is fitted once. The traditional controls include persistence, seasonality, direct and residual regression, boosted trees and spatial alternatives. Neural training uses 12 arms × 3 seeds (42, 123, 2026) × 96 AdamW updates per product. There is no validation refit, external checkpoint loading or early stopping. Predictions load only the current run's in-memory weights. Tree seed 43 is separate. See [engine](insar_stformer/engine.py), [kernels](insar_stformer/kernels/) and [roster](insar_stformer/contract.py).
3. The nominal 4 km ring selects available offsets by distance to the requested radius, without a hard 4 km cutoff. The graph uses random direction selection between opposite spatial offsets. Edge distances are positive. It retains the original seed-139 draws for 2 km then 4 km. Later unused radii do not change that graph and are omitted. The selfkm.* variants retain ring distances but substitute the site's own input. gt_self and Z use zero distances. Their gains cannot establish an advantage from neighboring displacement values.
4. A 51-name forecast includes 27 single runs and 24 triples, or 99 matrices per origin. D.L and P00 are distinct registered names with equal outputs. F.LM preserves the res_self regional mean over all historical sites. It blends the anchor and global-network between-block components and the anchor and block-trained within-block components. A scored subset can have a different mean.
5. For each stage, NCP first origin, Marand first origin, NCP second origin and Marand second origin are forecast in that order. The first horizon overlaps the second history in each region. Each forecast is sealed before reading the next history. All four seals are checked together before any scoring target is requested. The driver rechecks immutable receipts, cohorts, states and output hashes. Only after the complete development comparison can a real replay request later histories. Enforcement is in a single trusted process. The source is editable and the original blind separation of responsibilities cannot be recreated.

### Neural implementation details

- For each of the centered arms, subtract group history means and fit one scalar mean and population standard deviation over the resulting training histories, including all eight time positions. Use only supervised training rows for the group means of the targets. A constant input receives scale 1.
- An update uses one whole origin graph. Cycle forward through the training origins for 96 updates, 24 per NCP origin or 48 per Marand origin. Convert the four predictions to mm. Only the four centered branches then subtract prediction group means over eligible history rows. All branches select supervised rows for the loss. Add two mean Smooth L1 losses with beta 1, one for the four increments and one for their sum.
- The width-16 layer applies temporal attention before per-time spatial attention. Preserve the transpose of head and feature dimensions before flattening the spatial output. An 8-to-4 linear trend bypass is added to the residual head. The unused context layer is initialized before that bypass, affecting the seeded initialization.
- The protocol's `self_zero.g25` corresponds to `Z`. The code comment about no neighbor information applies only to the message slots. Zero-distance self messages still use shared block statistics. The real-neighbor substitution in the matched comparison changes F.L. It cannot measure a corresponding change to all of F.LM.

## Losses, comparisons and interpretation

For each seed and site let e be forecast minus observed displacement increments in mm. Net loss is the absolute sum of the four signed errors. Step loss is the mean of their four absolute values. Average sites first and then seeds. Score all methods on the same complete targets. Report missing outcomes separately. Require 500 scored sites and at least four blocks with 25 scored sites, together with a nine-site minimum for nonempty history blocks. Invalid inputs abort. Insufficient scoring coverage produces an indeterminate decision and stops advancement.

Squared net error is decomposed into the squared regional bias, weighted variation among block means and weighted variation within blocks, all on scored support. These terms do not add to MAE. With unequal blocks the denominator changes in each paired block resample. The 2,000 draws at seed 4300 describe spatial sensitivity within an origin.

The primary gain equals reference minus F.LM loss in mm. Success requires every one of 46 controls × two metrics × two dates × two regions to exceed 1e-10 mm. An exact threshold tie fails. Thirteen secondary pairs yield 104 contrasts, 32 of which repeat primary contrasts. They cannot rescue the primary result. Retain negative outcomes and ties.

| Stage | Historical site-origins | Scored | Wins | Losses | Conjunction |
|---|---:|---:|---:|---:|---|
| Development | 56,684 | 56,670 | 318 | 50 | Failed |
| Later | 56,581 | 56,457 | 222 | 146 | Failed |

[Reference files](insar_stformer/reference/) contain the aggregate windows of the prior development reconstruction and later audit, omitting administrative fields. Their upstream SHA-256 values are embedded. They are never model features. Each completed stage checks all keys, types, availability, 396 run summaries, 204 methods, contrasts, resampling summaries and decompositions. Numeric tolerance is absolute 1e-9 in each field's own units. All 472 directions, individual seed signs and threshold flags also have to agree. A tolerance match does not imply bitwise identity. Changes to a single directional call fail the strict replay.

The training and source code are provided for critical reuse. Each region has only two later origins. Sites recur and histories overlap. The shared research choices used both regions' development outcomes, including NCP outcomes that mature after Marand's later issue dates. Do not treat the stacked comparisons as independent trials, infer cross-region generalization, or claim verified vintage availability or regional causality.
