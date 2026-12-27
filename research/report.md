# When local gains vanish in 360-day InSAR displacement forecasts

> Author   /   Rainb0W274

## Abstract

A spatial correction can improve the pattern of a displacement forecast while leaving a large regional bias. We examined when this happens in two fixed interferometric synthetic aperture radar (InSAR) archives. We forecast four 90-day displacement increments in the North China Plain and Marand, Iran, using displacement history and geometry. After development, we froze one candidate and compared it with 46 references at two later origins per archive. The candidate preserved its residual ridge background's regional mean over all sites with complete histories. It improved both net and mean increment absolute error over that background at all four origins. Yet it beat only four references consistently and failed 146 of 368 required comparisons. A historical median had lower net error at three origins. In a matched comparison, a locally centered training task reduced seed-averaged within-block squared error at all four origins. Net absolute error improved twice, once by just 0.000052 mm. At the later North China Plain origin, the candidate's 69.57 mm net mean absolute error equalled the magnitude of its signed bias at recorded precision. We show how a change of scoring support and cancellation between increments affect apparent gains. These retrospective, same-area results do not establish operational performance or geographic transfer.

## 1   Which part of a spatial forecast helped?

A map can capture differences between nearby sites while putting the entire area too high or too low. Conversely, a model can improve a regional mean while providing little information about where displacement will occur. These errors have different consequences for a forecast of the net change at a site.

We ask three linked questions. Does the identity of a neighbor add information beyond the training task? What changes if a forecast can redistribute displacement between blocks but must retain an existing regional mean? When does an improvement in a component reach the absolute error on the original displacement scale?

We follow these questions from development interventions to one fixed temporal evaluation. The primary claim concerned consistent superiority. Its failure motivates a narrower, testable result about which errors a mean-preserving correction can remove. The loss identities used to interpret that failure were applied after the evaluation.

> Keywords   InSAR   /   displacement   /   spatial forecasts   /   temporal validation

<!-- page -->

## 2   Prior work and development evidence

### 2.1   Where the comparison begins

Peng et al. [1] used independent components and regional clustering before forecasting. Wang et al. [2] combined spatial decomposition, component prediction and reconstruction in the Lubei Plain. Removing scene-mean increments during evaluation narrowed LGTM's RMSE advantage over persistence in all three subregions, by more than half in two [3]. We constrain the forecast mean before scoring. Cheng et al. [4] reported better local consistency with limited improvement in overall accuracy. Their consistency diagnostic concerns spatial relationships. Our within-block term measures error against observed displacement.

An et al. [5] evaluated spatial features in multiple landslide settings. Zang et al. [6] reported different rankings for short and longer forecasts. These provide reasons to test whether benefits recur across regions and horizons. Differences in target, sensor geometry, external predictors and sampling preclude numerical rankings across studies.

Forecast reconciliation already allows selected aggregates to remain fixed [7]. Randomized hierarchies can retain their structure while changing membership [8]. We use related controls to separate the information in messages, the population used for centering and the means retained after prediction. We compare the resulting forecasts on the same sites under two losses.

### 2.2   What led to the candidate

An early Guangzhou audit found that 87.50% of validation site-period targets in a random split also appeared as training labels. The last input required observations 6 to 24 days beyond the forecast origin. We excluded those scores and weights. Guangzhou and an earlier North China product supply historical context only.

| Development question | Finding on the development origins | Boundary |
|---|---|---|
| Do the actual neighbors matter? | On two North China origins, a local model gained 1.200 and 2.044 mm over its background. Only 0.018 and 0.045 mm remained against repeated self inputs at the same distances. | An alternative set of nearby sites reversed one comparison. |
| H1. Does geography help? | At fixed 25-pixel outputs, geographic 50-pixel parent blocks beat three whole-block rearrangements in both products. | Smaller geographic groups still had lower net MAE at all four origins. |
| H2. Predict the block mean separately? | The common-error and both MAE criteria passed only in North China. | The Marand net losses increased by 0.144 and 0.808 mm. |
| H3. Learn local weights? | The historical adaptive rule failed in both products. | Denser overlapping origins added no independent years. |

Table 1. Exploratory results. H1 to H3 followed earlier development inspections. Common error combines regional bias squared and between-block net MSE. The supplement preserves the sequence, including failed attempts, corrected counts and changes of product.

<!-- page -->

## 3   Products, forecast origins and evaluation

### 3.1   Information available to a forecast

North China Plain (NCP) vertical estimates use ascending observations, January 2015 as time reference and GNSS control [9,10]. We interpret subsidence as negative. Horizontal motion can affect these estimates. We assign monthly estimates to month ends. Marand uses descending frame 079D_05210_131313, exported December 2025 and catalogued May 2026 [11,12]. We assume frame-relative line-of-sight shortening is positive. Reference motion can affect increments. We kept native signs and fitted each product separately.

Eight consecutive 90-day increments predict four jointly. Endpoints use exact observations or linear interpolation. Separately for history and labels, every native sample from the first left to the final right support must be finite, including unused interior dates. Intervals cannot exceed 90 days. Every Marand gap flag in that span must be zero. Zero displacement is valid. Zero publication lag defines the retrospective calendar. No external drivers enter the forecast.

| Product and origin | Day 360 | Last native support | History | Scored | Blocks |
|---|---|---|---|---|---|
| NCP   2023-09-30 | 2024-09-24 | 2024-09-30 | 19,037 | 18,956 | 36 |
| Marand   2022-02-19 | 2023-02-14 | 2023-02-14 | 9,294 | 9,294 | 16 |
| NCP   2024-09-30 | 2025-09-25 | 2025-09-30 | 18,956 | 18,941 | 36 |
| Marand   2023-02-14 | 2024-02-09 | 2024-02-09 | 9,294 | 9,266 | 16 |

Table 2. Evaluation in execution order. Counts are site-origin records. Blocks shown have at least 25 scored sites. The NCP labels require 6 and 5 additional days of native support.

### 3.2   Temporal separation and its limits

NCP training origins fell on 30 September in 2017-2020. Development used 2021 and 2022. Marand used 28 February 2018 and 23 February 2019 for training, then 1 March 2020 and 24 February 2021 for development. Only mature training labels entered fitting. We selected the candidate after development, froze the design locally and used one scoring pass. There was no public preregistration timestamp.

History eligibility determined the graph, centering and predictions. The common scoring subset required all four outcomes. Earlier label checks share 13 and 30 native dates with the next history checks in NCP and Marand. We sealed each earlier forecast before admitting its successor's history, kept parameters fixed and sealed all forecasts before requesting evaluation labels. This order limits downstream leakage [13]. NCP development extended to 30 September 2023, later than both Marand test origins. The design therefore supplies a separate temporal holdout within each archive, with no common prospective issue date.

<!-- page -->

## 4   Holding the regional forecast fixed

### 4.1   Backgrounds and forecast components

Direct ridge D predicts increments from the site's history. Residual ridge F adds a self-history correction learned on forward training errors. Those errors came from three annual origins in NCP and one in Marand. Ridge standardized features on the fitting histories and penalized slopes by 0.1 times the labeled row count, leaving the intercept free. Let H denote the chosen background, F for the primary forecast and D for a secondary comparison.

At each horizon, J broadcasts the history population mean and B broadcasts each block mean. The native grid uses 25 by 25 pixel blocks anchored at the core corner, retaining partial blocks. All sites have equal weight. Write C = I − B for the within-block operator and M = B − J for the between-block operator. The outputs zL and zG come from block-centered and region-centered training, respectively. Each model was fitted separately and shared parameters across sites in one archive. Centering changes inputs, scale, targets and the predictions entering the loss together. Training target means use labeled sites. Prediction centering uses all complete histories.

![Figure 1. Development forecasts and their net MAEs in mm. Rows change the between-block term. Columns change the origin of the within-block prediction. The lower left forecast with H = F became the fixed candidate.](figures/01_design.svg)

### 4.2   Matched changes

For either background, set m = M(zG − H)/2, L = H + C(zL − H)/2 and LC = H + C(zG − H)/2. The other two forecasts are LM = L + m and G = LC + m. All preserve JH. Only L and LC must preserve BH. LM − G = C(zL − zG)/2 is identical across backgrounds when the component forecasts are held fixed. A change in its MAE gain can therefore reflect how the same correction interacts with different starting errors. We chose F.LM because it could change block means and improved both losses over F.G at all four development origins. This alternative followed an unsuccessful calibration experiment.

<!-- page -->

## 5   Fitting, controls and decision rule

### 5.1   What the neural branches can see

We used a one-layer InSAR-STFormer of width 16 with two attention heads. Each neural fit used 96 AdamW updates, learning rate 0.001, weight decay 0.01, gradient norm cap 1 and dropout 0.1. The training loss combined Smooth L1 terms on increments and net change. Runs used seeds 42, 123 and 2026. We retained every run. Histogram gradient boosting (HGB) used one fixed seed, 43.

In both candidate branches the eight message slots repeat the focal displacement history. They retain distances from the nominal 4 km ring. With identical values v and normalized attention weights, the weighted sum at evaluation equals v. Distances can affect training under dropout. Centering and projection still use information from other sites. The candidate's comparison with its own background cannot establish a benefit from real neighbor messages.

Controls include zero change, last, seasonal and median extrapolations, direct and corrected ridge, HGB, local and block predictors, graph replacements, shrinkage and matched combinations. The median repeats the median of the eight increments four times. The 46 references include related variants. The supplementary protocol lists every label in order. The secondary-only forecast D.L is algebraically identical to the primary reference P00. Each origin has 51 method labels and 99 run records.

### 5.2   Point losses and conditional uncertainty

For site i and increment h let e(i,h) be prediction minus observation in mm, and E(i) the sum of its four errors. On the same scored set at one origin and for one run, define

> A = mean over sites of |E(i)|.      P = mean over sites and steps of |e(i,h)|.

We average A and P across runs after computing absolute errors. The gain for each loss is reference minus candidate. Coverage requires at least 500 scored sites and at least four blocks with 25 or more scored sites each. Each occupied history block must have at least nine sites. We draw occupied blocks with replacement 2,000 times per origin, sharing draws across methods and retaining all sites with multiplicity. The 2.5th and 97.5th percentiles describe spatial sensitivity at that origin. Dependence can persist across blocks and years [14].

### 5.3   Primary hypothesis H4

H4 required F.LM to improve both losses by more than 1e-10 mm against every reference at both origins in each archive. One failure defeats the conjunction given complete coverage. Missing coverage would leave a decision indeterminate. The tolerance distinguishes numerical ties. It has no engineering interpretation. The 104 secondary cells include 32 primary cells. They cannot rescue H4. The number of conditions is a design choice, with no interpretation as a sample size.

<!-- page -->

## 6   Results of the fixed temporal evaluation

### 6.1   The candidate improved on F and failed H4

All four origins met the coverage rule. Of 56,581 histories, 56,457 had complete outcomes. Predictions for the other 124 remained in the forecast population. Across 368 primary cells F.LM recorded 222 improvements, 146 losses and no ties. NCP failed 80 of 184 conditions and Marand failed 66 of 184. Each archive therefore failed H4 on its own.

| Net MAE, mm | NCP 2023 | NCP 2024 | Marand 2022 | Marand 2023 |
|---|---|---|---|---|
| F.LM   candidate | 15.379 | 69.567 | 15.318 | 9.568 |
| F   residual ridge | 17.202 | 69.575 | 15.394 | 13.129 |
| D   direct ridge | 16.353 | 50.861 | 8.560 | 9.728 |
| Median | 11.889 | 38.551 | 6.033 | 35.115 |
| Zero change | 14.659 | 47.326 | 7.346 | 21.509 |
| HGB | 16.120 | 34.637 | 9.202 | 9.094 |
| References beaten | 37 / 46 | 12 / 46 | 16 / 46 | 25 / 46 |

| Step MAE, mm | NCP 2023 | NCP 2024 | Marand 2022 | Marand 2023 |
|---|---|---|---|---|
| F.LM   candidate | 5.514 | 17.435 | 13.398 | 13.515 |
| F   residual ridge | 5.931 | 17.471 | 13.594 | 13.692 |
| D   direct ridge | 6.379 | 12.855 | 13.563 | 16.996 |
| Median | 5.052 | 10.707 | 15.257 | 23.689 |
| Zero change | 5.448 | 13.091 | 15.411 | 22.316 |
| HGB | 6.396 | 9.294 | 14.336 | 18.933 |
| References beaten | 43 / 46 | 12 / 46 | 38 / 46 | 39 / 46 |

Table 3. Selected interpretable comparators. Lower MAE is better. Dates identify forecast origins. Counts use full precision over all references in Figure 2. Product columns describe different observables.

### 6.2   Which comparisons survived?

F.LM improved on F in all eight cells. Five block resampling ranges spanned zero. F had higher net MAE than D at every origin. Both the median and zero change achieved lower net MAE than F.LM on three dates. HGB also beat F.LM in net MAE on three dates, with a different exception. At the later NCP origin, the 0.00737 mm gain over F accompanied an 18.706 mm loss to D. Even a favorable comparison with the starting forecast can coexist with a large deficit against a simpler alternative.

In Table 3 order, 2, 34, 8 and 1 references beat F.LM on both metrics at a given origin. These counts are descriptive. F.LM beat 11 references on both metrics at both NCP dates and five at both Marand dates. The intersection contained four names. Development had already failed 50 conditions despite beating 17 references throughout. Its origins informed selection. The change in counts alone cannot diagnose overfitting.

<!-- page -->

## 6.3   Every primary reference

![Figure 2. All 368 registered differences, in mm. Each cell is reference minus F.LM, so positive gains favor the candidate. The four labels beaten across all eight columns were F.LC, res_self (F), res_near and shrink46. The comparison table retains unrounded gains. The source summaries include the individual seed contrasts.](figures/02_primary.svg)

<!-- page -->

## 7   What changed with the spatial constraint?

### 7.1   The same correction had different effects

At each NCP origin, adding the between-block term to L improved both losses under F and D. Switching the within-block source in G did too. Neither background met this joint secondary condition in Marand. Taken alone, D.LM improved on D.G in all eight cells. With F, the same within-block change increased net MAE on both Marand dates. This difference follows from evaluating a fixed correction against different errors. It supplies no evidence that the two backgrounds learned different geographies.

![Figure 3. All secondary comparisons. Positive entries favor the first method. The first two rows isolate the two component replacements against the residual ridge background. Each pair uses identical scoring sites.](figures/03_secondary.svg)

### 7.2   Neighbor identity and the local learner

Replacing the repeated histories in F.L with real ring-neighbor histories improved both MAEs only at the later Marand origin, by 0.00805 and 0.00150 mm. Both block resampling ranges included zero. This tests a single graph substitution. The full secondary set contained 60 positive and 44 negative differences.

F.LM beat F.RM on both metrics at the first NCP and second Marand origins, and lost both elsewhere. F.RM changes the local learner to ridge while retaining the global network. The objectives also differ. This comparison cannot isolate an attention mechanism. At the later Marand origin F.LM gained 3.561 mm in net MAE over F yet lost 0.681 mm to the fixed shrinkage control F.S = F.L − M(F)/2.

<!-- page -->

## 8   Why the local improvement was insufficient

### 8.1   Squared error on the common scoring sites

Let b be the mean signed net error, and b(k) the mean in block k, recomputed on the scored population for each run. Net mean squared error (MSE) is the sum of b², the site-weighted mean of (b(k) − b)² and the mean squared deviation of each error from its block mean. We average the three terms separately over runs. Their shares describe squared error only.

![Figure 4. Signed bias and the registered squared-error components. This display was prepared after scoring. Each group shows the two ridge backgrounds and the candidate. Columns report signed bias, MAE and MSE components in physical units.](figures/04_errors.svg)

At NCP 2024, moving from F to F.LM reduced the between-block component from 369.37 to 273.05 mm² and the within-block component from 248.09 to 159.32 mm². The regional term changed from 4,839.58 to 4,839.60 mm² and accounted for 91.80% of F.LM net MSE. D had a much smaller regional term of 2,586.17 mm². Among scored sites, mean observed change was −47.215 mm and F.LM predicted +22.353 mm, a bias of +69.567 mm calculated from unrounded means. These are grid averages relative to the product reference.

Across F.G and F.LM, replacing only the within-block source reduced the seed-averaged within-block component on every date (Table 4). The change was uneven across runs. On Marand 2022 the reductions were −1.028, −0.513 and +3.544 mm². Only the third run improved this component.

<!-- page -->

## 8.2   Two views of the same absolute error

This post-hoc calculation adapts the quantity and allocation decomposition of Pontius [15, Chapters 8-9]. Take sites as strata with four increments each. At each origin and for each run define R = A − |b| and T = 4P − A. The triangle inequality gives R and T nonnegative. Averaging over runs follows the decomposition.

> Net MAE A = |b| + R.      Four times step MAE 4P = |b| + R + T.

R equals twice the smaller of the site means of the positive and negative parts of E, expressed as nonnegative magnitudes. It measures what cancels when averaging signed net errors across sites. If every error has the same sign, R vanishes and no redistribution that preserves the scored mean can lower A. T measures cancellation across increments within sites. R has no block dependence. For any gain defined as reference minus candidate, the two expressions for net gain are ∆|b| + ∆R and 4∆P − ∆T.

| Origin | Within G | Within LM | ∆A | ∆ abs(b) | ∆R |
|---|---|---|---|---|---|
| NCP 2023 | 110.636 | 99.253 | +0.200158 | +0.007717 | +0.192441 |
| NCP 2024 | 167.348 | 159.316 | +0.000052 | +0.000052 | 0.000000 |
| Marand 2022 | 34.247 | 33.580 | −0.000926 | 0.000000 | −0.000926 |
| Marand 2023 | 62.559 | 59.706 | −0.066326 | +0.000787 | −0.067113 |

Table 4. Post-hoc view of F.G minus F.LM. Within-block net MSE is in mm². All gains are in mm. Additional decimals show the numerical identities and carry no claim about instrument accuracy.

### 8.3   Why the scoring population matters

If a net correction d sums to zero over all histories U, its mean over scored sites S is minus the sum of d over the omitted sites divided by the size of S. At NCP 2024, 15 histories lacked complete labels. For F.G and F.LM, A equalled positive b at recorded precision in each run. Their 0.0000521 mm net difference came entirely from the scored mean. Only 3 of 36 blocks cleared the gain threshold. The other 33 can include ties. At least 21 blocks were complete. If both errors are nonnegative throughout a complete block, equal block means force equal net MAE there. The resampling range was −0.00044 to +0.00075 mm. At NCP 2023, 35 blocks favored it (+0.13864 to +0.26820 mm). Against F at NCP 2024, by contrast, F.LM removed a remainder of 0.007542 mm while increasing the absolute bias by 0.000170 mm. The balance explains its small net gain over F.

### 8.4   Why the time horizon matters

At Marand 2022 all histories were scored. Against D, F.LM improved steps 1 and 4 and worsened steps 2 and 3. The sum of step MAEs fell by 0.663603 mm. Cancellation T fell from 45.694071 to 38.271766 mm. The net gain was therefore 0.663603 − 7.422305 = −6.758702 mm. Improving step accuracy alone can worsen the forecast of net change.

<!-- page -->

## 9   Discussion

### 9.1   A diagnostic for spatial forecast comparisons

The most revealing comparison fixed the background, the between-block forecast and the scoring sites. A change of local training reduced the average within-block squared term four times, yet its net MAE gain changed sign across archives. At Marand 2022 both models shared the same scored bias and the absolute loss still worsened. At NCP 2024 the net gain was entirely a difference in scored means. At NCP 2023 there was appreciable room above the bias bound and the gain persisted across most blocks.

These cases suggest a reporting practice. Start from direct temporal baselines. Report the loss of the background, the loss after correction and the gain over a matched message control. Identify the population on which each mean is fixed. For multi-step targets report both the sum of step losses and the loss of the sum. A lower bound computed from future errors can explain a result. It cannot tell a forecaster in advance which model to use.

### 9.2   Why a more flexible choice may still fail

In development, even a hindsight choice of one convex mixing weight per block for the specified local network and ridge endpoints yielded best net MAEs of 11.328 and 10.046 mm in NCP. The regional alternative reached 10.483 and 9.160 mm. Those mixtures could not change block means. A separate 125-setting search found no setting beating all 19 earlier controls on both metrics within any of six eligible origin-background combinations. That search used a different family. Neither diagnostic bounds all spatial models.

The stringent primary rule expresses uniform superiority. One near-duplicate or one small loss can defeat it. The large losses to simple controls in Table 3 rule out rounding as the main issue. Failing H4 leaves possible benefits for individual uses open. No utility threshold, regional pooling rule or retrospective model selection replaces the original decision.

### 9.3   Limits of the evidence

We have two later origins per product, reused locations and overlapping histories. Increasing the frequency of development replays gave 25 mature forecasts for direct ridge in NCP, up from three. Marand remained at one. The information available to calibrate decisions was more limited still. Seeds quantify training variability. Neither a count of sites nor resampling supplies additional independent years. The NCP core spans 114.30–115.50°E, 36.35–37.55°N. Marand spans 45.25–46.25°E, 37.95–38.95°N. Full blocks span about 19.2 × 24.0 and 21.8 × 27.8 km respectively. Equal site weights describe these cores only. A different reference or sampling mask can alter a regional mean. Upstream inversion, filtering and quality selection may have used later observations. We lack as-issued historical snapshots. The results do not identify hydrological causes or the effect of a specific processing step. Reserved spatial areas remained outside the analysis.

<!-- page -->

## 10   Conclusion and research materials

F.LM improved on its background F in all eight origin-metric comparisons. That background itself was sometimes far behind a historical median or direct ridge. Even a smaller within-block squared error at every origin did not imply a consistent improvement in net absolute error. The empirical distinction depends on the background, the support used for scoring and the time scale used to define loss.

A future assessment would need new dates or separately admitted products, an explicit decision cost and an issue-time archive to support operational claims. All four origins reported here are now known. We make no claim that a universal spatial scale, an optimal graph or an advance warning rule has been established.

### 10.1   What can a reader check?

The accompanying software (InSAR-STFormer 0.19.0) includes the original local protocol, two sets of aggregate results and the training and scoring code. The study ledger records earlier alternatives, errors in the legacy split, changes of input product and failures. Some earlier records are available only as historical summaries. The local freeze has no public timestamp.

The report builder generates the plots and verifies 472 paired directions in each stage. The two stages have 32 secondary comparisons apiece that repeat primary ones. For the later origins, the builder calculates the two MAE identities in Section 8 for 396 run summaries and 236 paired net differences, including 16 in both families. It checks the results against the aggregate record before writing figures. The forecasting program reads each reference file only after scoring that stage.

### 10.2   What the reconstruction reproduced

An internal reconstruction in version 0.18.0 obtained both original products from their providers. It reconstructed all 51 method outputs in a clean environment, using 72 neural fits of 96 updates each across both products. The replay required complete agreement on development decisions before evaluation of the known later dates. Across 14,168 floating fields per stage, the largest absolute difference was zero. The other 4,688 fields per stage also agreed.

Afterward, the project compared point-order digests and prediction digests with its original receipts. All four later origins matched, each with 99 prediction matrices. Those receipts remain outside the distributed software. A reader can check the bundled aggregates and rerun the computational path. Repeating these known dates cannot supply another blind test or authenticate the earlier custody process.

> The spatial reserves were excluded. No new observations entered this report.

<!-- page -->

## 11   Data, software and disclosures

### 11.1   Reproduction pathways

The root README describes three levels of verification. The table and figure scripts need no provider files. Synthetic inputs exercise both readers and the complete model roster. The strict real replay uses fixed products and a narrow reference environment. This replay recalculates errors on the original observations. Spatial sensitivity intervals in this report come from stored summaries of paired block draws.

The documented reference device was an RTX 4080 with CUDA 12.1 and PyTorch 2.5.1 on Windows. In the internal synthetic comparison, the largest method-level CPU to GPU MAE differences were 0.052599 mm on development and 0.088830 mm on later artificial windows. These numbers describe artificial inputs only. Compare convergence and decisions separately when changing hardware. We have no evidence of numeric equivalence across all devices.

### 11.2   Data sources and use

The original products are identified in [10] and [12]. The software checks both file lengths, MD5 and SHA-256 digests before analysis. We cropped the approved core regions, applied the documented time rules and calculated increments. The containers and compressed blocks can cover a broader area than the extracted core. The software limits logical values admitted to computation. It cannot establish physical byte isolation or the dates at which up-to-date products were originally available.

Contains public sector information licensed under the Open Government Licence v3.0. The source register documents the provider terms and differing license metadata for NCP. The distribution excludes the original archives, trained weights, individual predictions and per-site coordinate arrays. It records grid and exclusion boundaries. No provider endorsement is implied.

### 11.3   Review status

Separate project tasks reviewed the implementation, isolation, arithmetic and reproduction. External replication and peer review remain outstanding. Generative AI assisted with programming, literature triage, checking calculations and drafting. The post-hoc interpretation used aggregate results. It left the registered decision unchanged.

The original report and figures carry [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source code carries the MIT license. The original datasets and third-party materials retain their own terms. The project is preparing a software archive and makes no claim of journal publication.

> Technical report   /   Retrospective temporal evaluation   /   27 December 2026

<!-- page -->

## References

[1] Peng, M. et al. (2024). Characterization and prediction of InSAR-derived ground motion with ICA-assisted LSTM model. Remote Sensing of Environment 301, 113923. [Article](https://doi.org/10.1016/j.rse.2023.113923)

[2] Wang, Y. et al. (2026). Non-negative matrix factorization-assisted independent component analysis for land subsidence feature decomposition and attribution in Lubei Plain … [title abbreviated]. International Journal of Applied Earth Observation and Geoinformation 146, 105097. [Article](https://doi.org/10.1016/j.jag.2026.105097)

[3] Luo, G. et al. (2026). LGTM: A Time Series Model for Large-Scale Geospatial Land Subsidence Prediction. Remote Sensing 18, 4334. [Article](https://doi.org/10.3390/rs18244334)

[4] Cheng, S. et al. (2026). PEGNet: A Peridynamics-Inspired and Emergent-Feature-Conditioned Spatio-Temporal Graph Neural Network for Land Subsidence Modeling. Remote Sensing 18, 3282. [Article](https://doi.org/10.3390/rs18193282)

[5] An, B. et al. (2026). A unified deep learning framework coupling InSAR-derived spatiotemporal kinematic features for robust landslide displacement prediction. Remote Sensing of Environment 342, 115469. [Article](https://doi.org/10.1016/j.rse.2026.115469)

[6] Zang, M. et al. (2026). Spatio-Temporal Analysis and Forecasting of Ground Subsidence in a Rapidly Urbanizing Area of the North China Plain: Hazard Zoning and Road Exposure Screening. Remote Sensing 18, 4418. [Article](https://doi.org/10.3390/rs18244418)

[7] Zhang, B., Kang, Y., Panagiotelis, A. & Li, F. (2023). Optimal reconciliation with immutable forecasts. European Journal of Operational Research 308, 650-660. [Article](https://doi.org/10.1016/j.ejor.2022.11.035)

[8] Zhang, B., Panagiotelis, A. & Li, H. (2025). Constructing hierarchical time series through clustering: Is there an optimal way for forecasting? International Journal of Forecasting 41, 1022-1036. [Article](https://doi.org/10.1016/j.ijforecast.2024.10.002)

[9] Wu, Z. et al. (2026). Ongoing Aquifer-System Compaction in the Alluvial-Lacustrine Plain, Central North China Plain. Geophysical Research Letters 53, e2026GL126031. [Article](https://doi.org/10.1029/2026GL126031)

[10] Wu, Z. (2026). InSAR deformation time series in the North China Plain during 2015-2025. Figshare, version 1. [Dataset](https://doi.org/10.6084/m9.figshare.33170795.v1)

[11] Elliott, J. R. et al. (2026). Deformation, strains and velocities for the Alpine Himalayan Belt from trans-continental Sentinel-1 InSAR & GNSS. Remote Sensing of Environment 338, 115320. [Article](https://doi.org/10.1016/j.rse.2026.115320)

[12] Elliott, J. R. et al. (2026). Deformation, Strains and Velocities for the Alpine Himalayan Belt from trans-continental Sentinel-1 Interferometric Synthetic Aperture Radar (InSAR) & GNSS. NERC EDS Centre for Environmental Data Analysis. Cited 27 December 2026. [Catalogue](https://catalogue.ceda.ac.uk/uuid/5c8a8297aed24118b23440f6742b860e/)

[13] Hewamalage, H., Ackermann, K. & Bergmeir, C. (2023). Forecast evaluation for data scientists: common pitfalls and best practices. Data Mining and Knowledge Discovery 37, 788-832. [Article](https://doi.org/10.1007/s10618-022-00894-5)

[14] Roberts, D. R. et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography 40, 913-929. [Article](https://doi.org/10.1111/ecog.02881)

[15] Pontius Jr., R. G. (2022). Metrics That Make a Difference. Springer. Chapters 8-9, equations 8.5-8.7 and 9.4-9.7. [Book](https://doi.org/10.1007/978-3-030-70765-1)
