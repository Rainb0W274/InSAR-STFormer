# When local gains vanish in 360-day InSAR displacement forecasts

> Author   /   Rainb0W274

## Abstract

We asked whether a spatial correction that improves local forecasts also reduces the error in 360-day displacement. We used fixed interferometric synthetic aperture radar (InSAR) products covering the North China Plain (vertical estimates) and Marand, Iran (descending line of sight). The candidate predicts four 90-day increments from eight past increments and site geometry.

After development we froze one candidate, F.LM, and 46 references. At two later origins per archive, F.LM improved both mean absolute errors (MAE) over its own residual ridge background. It beat only four references consistently and lost 146 of 368 required comparisons. Both regions failed the primary criterion. A historical median achieved lower net MAE at three origins.

## 1   Which improvement reached the final forecast?

![Matched comparison. Within-block and total mean squared error (MSE) use the same scale. The separate MAE panel shows the error in net displacement. See Tables 4 and 5.](figures/overview.svg)

Replacing one local prediction component lowered both within-block and total net MSE at all four origins, averaged over three seeds. Net MAE improved twice, once by only 0.000052 mm. We examine how the loss function, scoring population and cancellation across increments affect this result. These explanations use already scored forecasts. The evidence concerns later dates in the same areas. Real-time skill and geographic transfer remain untested.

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

North China Plain (NCP) vertical estimates use ascending observations, a January 2015 reference and GNSS control [9,10]. Downward is negative. Horizontal motion can affect these values. Monthly files named for month starts are assigned month ends. Version 1 was released on 6 December 2026. Marand uses descending frame 079D_05210_131313, exported in December 2025 and catalogued on 22 May 2026 [11,12]. Its reference lies inside the frame but outside the core. We assume line-of-sight (LOS) shortening is positive. The sign of this export lacks an independent check. We retained both native signs, made no LOS-to-vertical conversion and fitted each product separately.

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

Only complete histories determined graph membership and prediction centering. Scoring also required all four outcomes. In each product the first later label and the next history share native support dates (13 in NCP, 30 in Marand). We sealed forecasts in order and requested evaluation labels only after all forecasts were sealed [13]. NCP development labels extend to 30 September 2023, later than both Marand evaluation origins. These are within-product holdouts without a common prospective issue date.

At zero extra lag, the last support for each label coincides with the next origin where one exists. The archived 30- and 90-day delay scenarios each remove the last required input at all 14 origins and break all 12 successive label handoffs. This tests the calendar only. It gives no delayed-forecast scores.

<!-- page -->

## 4   Holding the regional forecast fixed

### 4.1   Backgrounds and forecast components

Direct ridge D predicts increments from site history. Residual ridge F adds a correction fitted to observed minus forward-predicted increments using self history. NCP supplied three such training origins and Marand one. Ridge standardized features on fitting histories and penalized slopes by 0.1 times the labeled row count with a free intercept. H denotes the background, F in the primary forecast or D in a secondary comparison.

At each horizon, J broadcasts the history population mean and B broadcasts each block mean. We use 25 by 25 pixel blocks anchored at the core corner, retaining partial blocks. All sites have equal weight. Write C = I − B for the within-block operator and M = B − J for the between-block operator. The outputs zL and zG come from block-centered and region-centered training, respectively. Each model was fitted separately and shared parameters across sites in one archive. Centering changes inputs, scale, targets and the predictions entering the loss together. Training target means use labeled sites. Prediction centering uses all complete histories.

![Figure 1. Development forecasts and their net MAEs in mm. Rows change the between-block term. Columns change the origin of the within-block prediction. The lower left forecast with H = F became the fixed candidate.](figures/01_design.svg)

### 4.2   Matched changes

For either background, set m = M(zG − H)/2, L = H + C(zL − H)/2 and LC = H + C(zG − H)/2. The other two forecasts are LM = L + m and G = LC + m. All preserve JH. Only L and LC must preserve BH. LM − G = C(zL − zG)/2 is identical across backgrounds when the component forecasts are held fixed. A change in its MAE gain can therefore reflect how the same correction interacts with different starting errors. We chose F.LM because it could change block means and improved both losses over F.G at all four development origins. This alternative followed an unsuccessful calibration experiment.

<!-- page -->

## 5   Fitting, controls and decision rule

### 5.1   What the neural branches can see

We used a one-layer InSAR-STFormer of width 16 with two attention heads. Each neural fit used 96 AdamW updates, learning rate 0.001, weight decay 0.01, gradient norm cap 1 and dropout 0.1. The training loss combined Smooth L1 terms on increments and net change. Runs used seeds 42, 123 and 2026. We retained every run. Histogram gradient boosting (HGB) used one fixed seed, 43.

Both neural branches have zero coordinate inputs. The eight spatial slots repeat the focal history and retain distances from a nominal 4 km ring, with no hard 4 km cutoff. Identical values v and normalized attention give v in each head at inference. Distance can still affect training with dropout. Centering and projection use other sites. The primary comparison cannot identify a benefit from real neighbor messages, spatial attention, temporal attention or distance alone.

Controls include zero change, last, seasonal and median extrapolations, direct and corrected ridge, HGB, local and block predictors, graph replacements, shrinkage and matched combinations. The median repeats the median of the eight increments four times. The 46 references include related variants. The supplementary protocol lists every label in order. The secondary-only forecast D.L is algebraically identical to the primary reference P00. Each origin has 51 method labels and 99 run records.

### 5.2   Point losses and conditional uncertainty

For site i and increment h let e(i,h) be prediction minus observation in mm, and E(i) the sum of its four errors. On the same scored set at one origin and for one run, define

> A = mean over sites of |E(i)|.      P = mean over sites and steps of |e(i,h)|.

We average A and P across runs after computing absolute errors. The gain for each loss is reference minus candidate. Before scoring, an occupied history block with fewer than nine sites halts the computation. Scoring coverage requires at least 500 sites and four or more blocks of at least 25 scored sites each. The paired spatial resampling uses 2,000 draws of occupied blocks with replacement per origin, retaining sites with multiplicity. It reweights fixed site losses without refitting or projecting again. The 2.5th and 97.5th percentiles describe sensitivity to spatial composition at that origin [14].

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

In Table 3 order, 2, 34, 8 and 1 references beat F.LM on both metrics. F.LM beat 11 references throughout NCP and five throughout Marand. Four appeared in both lists. Development informed selection and had already failed 50 conditions.

Net and step MAE improved in 90 and 132 of 184 comparisons, respectively. Of 368 primary gains, 215 exceeded 0.001 mm, 210 exceeded 0.01 mm and 186 exceeded 0.1 mm. Separately, 201 exceeded 0.1% of the reference MAE. These descriptive screens leave H4 unchanged.

<!-- page -->

## 6.3   Every primary reference

![Figure 2. All 368 primary differences, in mm. Each cell is reference minus F.LM, so positive gains favor the candidate. The four labels beaten across all eight columns were F.LC, res_self (F), res_near and shrink46. The comparison table retains unrounded gains. The source summaries include the individual seed contrasts.](figures/02_primary.svg)

<!-- page -->

## 7   What changed with the spatial constraint?

### 7.1   The same correction had different effects

At each NCP origin, adding the between-block term to L improved both losses under F and D. Switching the within-block source in G did too. Neither background met this joint secondary condition in Marand. Taken alone, D.LM improved on D.G in all eight cells. With F, the same within-block change increased net MAE on both Marand dates. This difference follows from evaluating a fixed correction against different errors. It supplies no evidence that the two backgrounds learned different geographies.

![Figure 3. All secondary comparisons. Positive entries favor the first method. The first two rows isolate the two component replacements against the residual ridge background. Each pair uses identical scoring sites.](figures/03_secondary.svg)

### 7.2   Neighbor identity and the local learner

Replacing repeated self histories in F.L with real ring-neighbor histories during training and prediction improved both MAEs only at the later Marand origin, by 0.00805 and 0.00150 mm. Both spatial ranges included zero. This substitution concerned F.L alone. The study did not make it in the full F.LM candidate. The secondary set contained 60 positive and 44 negative differences.

F.LM beat F.RM on both metrics at the first NCP and second Marand origins, and lost both elsewhere. F.RM changes the local learner to ridge while retaining the global network. The objectives also differ. This comparison cannot isolate an attention mechanism. At the later Marand origin F.LM gained 3.561 mm in net MAE over F yet lost 0.681 mm to the fixed shrinkage control F.S = F.L − M(F)/2.

<!-- page -->

## 8   Why the local improvement was insufficient

### 8.1   Squared error on the common scoring sites

Let b be the mean signed net error, and b(k) the mean in block k, recomputed on the scored population for each run. Net mean squared error (MSE) is the sum of b², the site-weighted mean of (b(k) − b)² and the mean squared deviation of each error from its block mean. We average the three terms separately over runs. Their shares describe squared error only.

![Figure 4. Signed bias and the archived squared-error components. This display was prepared after scoring. Each group shows the two ridge backgrounds and the candidate. Columns report signed bias, MAE and MSE components in physical units.](figures/04_errors.svg)

At NCP 2024, moving from F to F.LM reduced the between-block component from 369.37 to 273.05 mm² and the within-block component from 248.09 to 159.32 mm². The regional term changed from 4,839.58 to 4,839.60 mm² and accounted for 91.80% of F.LM net MSE. D had a much smaller regional term of 2,586.17 mm². Among scored sites, mean observed change was −47.215 mm and F.LM predicted +22.353 mm, a bias of +69.567 mm calculated from unrounded means. These are grid averages relative to the product reference.

Replacing the within-block source in F.G with that in F.LM reduced the average within-block component and the full net MSE at every origin (Table 4). Individual runs differed. At Marand 2022 the within-block reductions were −1.028, −0.513 and +3.544 mm². Only the third seed improved this component.

<!-- page -->

## 8.2   Two views of the same absolute error

This post-hoc calculation adapts the quantity and allocation decomposition of Pontius [15, Chapters 8-9]. Take sites as strata with four increments each. At each origin and for each run define R = A − |b| and T = 4P − A. The triangle inequality gives R and T nonnegative. Averaging over runs follows the decomposition.

> Net MAE A = |b| + R.      Sum of step MAEs 4P = |b| + R + T.

R equals twice the smaller of the site means of the positive and negative parts of E, expressed as nonnegative magnitudes. It measures what cancels when averaging signed net errors across sites. If every error has the same sign, R vanishes and no redistribution that preserves the scored mean can lower A. T measures cancellation across increments within sites. R has no block dependence. For any gain defined as reference minus candidate, the two expressions for net gain are ∆|b| + ∆R and 4∆P − ∆T.

| Origin | ∆Within | ∆MSE | ∆A | ∆ abs(b) | ∆R | Block wins |
|---|---|---|---|---|---|---|
| NCP 2023 | +11.3837 | +11.6618 | +0.200158 | +0.007717 | +0.192441 | 35 / 36 |
| NCP 2024 | +8.0319 | +8.0337 | +0.000052 | +0.000052 | 0.000000 | 3 / 36 |
| Marand 2022 | +0.6676 | +0.6676 | −0.000926 | 0.000000 | −0.000926 | 6 / 16 |
| Marand 2023 | +2.8530 | +2.8646 | −0.066326 | +0.000787 | −0.067113 | 8 / 16 |

Table 4. F.G minus F.LM, averaged over seeds. Within-block and total MSE gains use mm². Gains in A, absolute bias and R use mm. Wins count blocks above the net MAE tolerance. Rounding is for display only.

### 8.3   Why the scoring population matters

A correction summing to zero on the histories has scored mean equal to minus its sum on omitted sites divided by the number scored. NCP 2024 lacked complete labels at 15 sites. A equalled positive b at recorded precision for F.G and F.LM in every run. Their 0.0000521 mm difference came entirely from the scored mean. The 33 blocks without a win can include ties. At least 21 blocks were complete. If both forecasts have nonnegative errors throughout a complete block, preserving its mean forces equal net MAE there.

Against the different comparator F, F.LM removed 0.007542 mm of R while increasing absolute bias by 0.000170 mm at NCP 2024. That gives a larger net gain of 0.007372 mm.

### 8.4   Why the time horizon matters

At Marand 2022, F.LM beat direct ridge D on steps 1 and 4 and lost on 2 and 3. The sum of step MAEs fell by 0.663603 mm, but T fell from 45.694071 to 38.271766 mm. Net gain was 0.663603 − 7.422305 = −6.758702 mm. Differencing cumulative samples also gives an internal endpoint opposite signs in adjacent steps. That endpoint cancels in their sum. T describes forecast errors and cannot identify how much came from interpolation or any physical process.

<!-- page -->

## 9   Discussion

### 9.1   A diagnostic for spatial forecast comparisons

F.G and F.LM share the same forecast of each block mean on complete histories. On Marand 2022 every history was scored. There, the regional and between-block errors were fixed even after scoring. The within-block improvement of 0.667558 mm² passed fully into total MSE. Yet net MAE increased by 0.000926 mm. The choice between squared and absolute losses alone can change the ranking. Within-block MAE was not the measured component.

| Window | Low, mm | High, mm | Within | Total | Net MAE |
|---|---|---|---|---|---|
| NCP 2023 | +0.138642 | +0.268197 | + + + | + + + | + + + |
| NCP 2024 | −0.000437 | +0.000754 | + + + | + + + | + + + |
| Marand 2022 | −0.006195 | +0.003676 | − − + | − − + | + − − |
| Marand 2023 | −0.181806 | +0.040979 | + + + | + + + | − − − |

Table 5. F.G minus F.LM. Low and high are the paired spatial quantiles of net MAE gain. Signs show gains for within-block MSE, total MSE and net MAE in seed order 42, 123 and 2026. Only the first range lies entirely above zero. Neither exercise measures variation across new dates.

Report direct temporal baselines alongside matched controls. Identify the population on which each mean is fixed. For multi-step targets report the sum of step losses and the loss of the sum. A bias bound computed from future errors cannot select a model in advance.

### 9.2   Why a more flexible choice may still fail

In development, even a hindsight choice of one convex mixing weight per block for the specified local network and ridge endpoints yielded best net MAEs of 11.328 and 10.046 mm in NCP. The regional alternative reached 10.483 and 9.160 mm. Those mixtures could not change block means. A separate 125-setting search found no setting beating all 19 earlier controls on both metrics within any of six eligible origin-background combinations. That search used a different family. Neither diagnostic bounds all spatial models.

The stringent primary rule expresses uniform superiority. One near-duplicate or one small loss can defeat it. The large losses to simple controls in Table 3 rule out rounding as the main issue. Failing H4 leaves possible benefits for individual uses open. No utility threshold, regional pooling rule or retrospective model selection replaces the original decision.

### 9.3   Limits of the evidence

We have two later origins per product, reused locations and overlapping histories. Increasing the frequency of development replays gave 25 mature forecasts for direct ridge in NCP, up from three. Marand remained at one. The information available to calibrate decisions was more limited still. Seeds quantify training variability. Neither a count of sites nor resampling supplies additional independent years. The NCP core spans 114.30–115.50°E, 36.35–37.55°N. Marand spans 45.25–46.25°E, 37.95–38.95°N. Full blocks span about 19.2 × 24.0 and 21.8 × 27.8 km respectively. Equal site weights describe these cores only. A different reference or sampling mask can alter a regional mean. Upstream inversion, filtering and quality selection may have used later observations. We lack as-issued historical snapshots. The results do not identify hydrological causes or the effect of a specific processing step. Reserved spatial areas remained outside the analysis.

<!-- page -->

## 10   Conclusion and research materials

F.LM beat F on both metrics at each later origin. That starting forecast itself lost to direct ridge on net MAE at every origin. Figure 5 shows how far a mean-preserving method can start from the recorded displacement. Neither regional mean agreement nor a reduction in squared error guarantees better absolute error at individual sites.

![Figure 5. The product mean equals minus the signed bias of the zero-change control. Adding the F.LM bias gives the forecast mean. The two signs differ for NCP 2024 and Marand 2022. Markers summarize scored sites at each origin.](figures/bias.svg)

Operational claims would need new dates, an explicit decision cost and archives available at the stated issue dates. This study does not establish a universal spatial scale or an optimal graph.

### 10.1   What can a reader check?

The research release 1.0.0 preserves the 0.19.0 computation. It includes a renamed copy of the locally frozen design, two aggregate archives and the training and evaluation code. The ledger preserves early errors and failures. Some entries survive only as summaries. The local freeze has no public timestamp.

The builder checks 472 paired comparisons per stage, including 32 secondary repeats of primary cells. It also checks the loss identities for 396 later run summaries and 236 later net pairs, including 16 repeats. The forecasting program consults each stage's reference only after scoring.

### 10.2   Prior internal reconstruction

The project's 0.18.0 reconstruction obtained both originals and fitted all methods, including 72 neural fits of 96 updates each. Development checks preceded the known later dates. Project records report zero differences across 14,168 floating-point and 4,688 other fields per stage. All four later site-order and forecast digests matched prior receipts, each covering 99 matrices. These private records are outside this distribution. The bundled arithmetic check cannot authenticate earlier custody or restore a blind test.

<!-- page -->

## 11   Data, software and disclosures

### 11.1   Reproduction pathways

The root README separates offline checks of the supplied summaries, synthetic software tests and a strict replay of the known observations. The reference device was an RTX 4080 with CUDA 12.1 and PyTorch 2.5.1 on Windows. Spatial sensitivity ranges use archived paired block summaries.

Previous synthetic comparisons found maximum method MAE differences of 0.052599 mm on development and 0.088830 mm on later artificial windows between local CPU and GPU runs. Across three hosted CPU environments the maximum was 0.101862 mm. No paired direction changed in the hosted comparisons. These observations provide no numerical bound for the real forecasts.

### 11.2   Data sources and use

The original products are identified in [10] and [12]. The software checks both file lengths, MD5 and SHA-256 digests before analysis. We cropped the approved core regions, applied the documented time rules and calculated increments. The containers and compressed blocks can cover a broader area than the extracted core. The software limits logical values admitted to computation. It cannot establish physical byte isolation or the dates at which up-to-date products were originally available.

Contains public sector information licensed under the Open Government Licence v3.0. The source register documents the provider terms and differing license metadata for NCP. The distribution excludes the original archives, trained weights, individual predictions and per-site coordinate arrays. It records grid and exclusion boundaries. No provider endorsement is implied.

### 11.3   Generative AI use and review status

The project lead provided the original implementation, set research priorities and restrictions on data use, and controlled when the temporal evaluation could begin. OpenAI Codex and AI subagents assisted extensively with literature search and screening, hypotheses and controls, leakage checks, protocol drafts, code, experimental execution, calculations, interpretation, visualization and report writing. Exact underlying model versions were not consistently recorded.

The language models assisted with research and programming. The forecasting model in Section 5 produced estimates evaluated against archived displacement. Scripts drew the figures from recorded summaries. Synthetic inputs were confined to software and hardware checks. The post-hoc analysis did not change H4.

Separate AI tasks reviewed author-masked material for methods, InSAR interpretation and data consistency. These checks can share blind spots. External peer review and independent team replication remain outstanding. AI tools are not authors. The human author is responsible for the release, including the code, figures, references and interpretation.

The original report and figures carry [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code uses MIT. Original products and other third-party materials retain their terms.

> Technical report   /   Retrospective temporal evaluation   /   27 December 2026

<!-- page -->

## References

[1] Peng, M. et al. (2024). Characterization and prediction of InSAR-derived ground motion with ICA-assisted LSTM model. Remote Sensing of Environment 301, 113923. [Article](https://doi.org/10.1016/j.rse.2023.113923)

[2] Wang, Y. et al. (2026). Non-negative matrix factorization-assisted independent component analysis for land subsidence feature decomposition and attribution in Lubei Plain, and further integration with deep learning for subsidence prediction. International Journal of Applied Earth Observation and Geoinformation 146, 105097. [Article](https://doi.org/10.1016/j.jag.2026.105097)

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
