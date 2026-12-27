# When local gains vanish in 360-day InSAR displacement forecasts

[中文导读](#zh) · [Project](README.md) · [Report](research/report.pdf) · [Methods](METHODS.md) · [All figures and tables](research/README.md)

**A better local fit did not guarantee a better forecast of net displacement.** The frozen candidate F.LM beat its own ridge background F in eight of eight checks. Repeating the median of the last eight increments still gave lower net mean absolute error (MAE) at three of four later forecast dates.

## What changed when we switched the local correction?

F.G and F.LM share the same background and between-block prediction on sites with complete histories. We changed the source of the within-block correction. Each gain below is F.G loss minus F.LM loss, averaged over seeds 42, 123 and 2026. Positive values favor F.LM.

![Within-block and total squared error improved at four dates on average. Net MAE improved at only two.](research/figures/overview.svg)

| Archive and forecast date | Within-block MSE gain (mm²) | Total MSE gain (mm²) | Net MAE gain (mm) | Spatial range (mm) |
|---|---:|---:|---:|---:|
| North China Plain · 2023-09-30 | +11.384 | +11.662 | +0.200158 | [+0.138642, +0.268197] |
| North China Plain · 2024-09-30 | +8.032 | +8.034 | +0.000052 | [−0.000437, +0.000754] |
| Marand · 2022-02-19 | +0.668 | +0.668 | −0.000926 | [−0.006195, +0.003676] |
| Marand · 2023-02-14 | +2.853 | +2.865 | −0.066326 | [−0.181806, +0.040979] |

Only the first interval lies entirely above zero. The ranges describe sensitivity to resampling spatial blocks 2,000 times within each date. They cannot predict variability across future years. At Marand in 2022, just one seed improved both squared losses. [Per-seed results and unrounded values](research/tables/matched.csv)

## Why can these losses disagree?

Squared loss gives more weight to large errors. At each site, errors across the four increments can cancel before we take the absolute value. Across sites, MAE is bounded below by the absolute mean error. In North China in 2024 the observed mean was **−47.215 mm** and F.LM forecast **+22.353 mm**. The squared regional bias accounted for 91.80% of F.LM's net mean squared error (MSE) at that date. Moving errors around without changing the mean can do little for MAE when errors mostly have the same sign.

![Observed and forecast mean displacement by date, showing opposite signs in North China in 2024.](research/figures/bias.svg)

Both corrections preserve the mean over all 18,956 complete histories at that date. Only 18,941 sites could be scored. The tiny MAE difference tracks the change in absolute bias on that subset to the reported precision. It does not establish a useful measurement-scale gain. This is a post-hoc explanation of errors. The physical cause of the bias remains unknown. [Loss identities](research/DIAGNOSTICS.md) · [MSE components](research/figures/04_errors.svg)

## How demanding was the primary test?

We predicted four successive 90-day increments from the preceding eight. We scored the MAE of the 360-day sum and the mean of the four increment MAEs. The frozen rule required gains above 10⁻¹⁰ mm against **every** reference on both metrics and both later dates in each region. That threshold handles arithmetic precision. It does not measure practical importance.

| F.LM against 46 references | Wins | Losses | Ties | Criterion |
|---|---:|---:|---:|---|
| North China Plain · vertical estimate | 104 | 80 | 0 | Failed |
| Marand · descending line of sight | 118 | 66 | 0 | Failed |
| All comparisons | 222 | 146 | 0 | Failed |

Only four references lost in all eight checks. These 368 comparisons share dates, forecasts and sites. They are dependent. The matched F.G comparison above answers a narrower question than this all-controls test. [Comparison table](research/tables/contrasts.csv) · [Reference-by-reference figure](research/figures/02_primary.svg)

**Scope.** We fitted each fixed product separately. Development decisions drew on both regions, including outcomes in North China that matured after the later Marand forecast dates. Both evaluations are retrospective. The internal freeze had no public preregistration timestamp. F.LM combines ridge and two neural corrections. The neural message slots repeat the focal site's history while retaining geometry and group statistics. The separate real-neighbor substitution concerns F.L. The findings establish neither an independent benefit of attention or real neighbors nor their general futility. Real-time performance and geographic transfer remain open. [Secondary controls](research/figures/03_secondary.svg) · [Report §§3–7](research/report.md) · [Data provenance](SOURCES.md)

<a id="zh"></a>

# 局地误差下降，为什么 360 天净位移预测未必更准？

[中文首页](README.zh.md) · [中文摘要](research/SUMMARY.zh.md) · [报告全文](research/report.pdf) · [全部图表](research/README.md)

**固定候选 F.LM 在八项比较中都优于自己的岭回归背景 F，但四次后期起报中有三次，只重复过去八段增量的中位数，净位移平均绝对误差（MAE）就更低。**

## 只换局地修正，结果如何？

对历史完整的点，F.G 和 F.LM 的背景及块间预测相同。两者使用不同来源的块内修正。下表用 F.G 的损失减去 F.LM 的损失，再对种子 42、123、2026 取平均。正值表示 F.LM 误差更低。

![块内和总体均方误差四次都降低，净位移 MAE 只在华北两次降低。](research/figures/overview.svg)

| 地区与起报日 | 块内均方误差改善（毫米²） | 总体均方误差改善（毫米²） | 净位移 MAE 改善（毫米） | 空间重抽区间（毫米） |
|---|---:|---:|---:|---:|
| 华北平原 · 2023-09-30 | +11.384 | +11.662 | +0.200158 | [+0.138642, +0.268197] |
| 华北平原 · 2024-09-30 | +8.032 | +8.034 | +0.000052 | [−0.000437, +0.000754] |
| 马兰德 · 2022-02-19 | +0.668 | +0.668 | −0.000926 | [−0.006195, +0.003676] |
| 马兰德 · 2023-02-14 | +2.853 | +2.865 | −0.066326 | [−0.181806, +0.040979] |

只有第一行的区间完全高于零。每次起报单独对空间块重抽 2,000 次，区间只描述结果对空间样本的敏感性，不能据此推算未来年份的波动。马兰德 2022 年的两个均方误差虽然平均下降，但只有一个种子同时改善了这两项。[逐种子数据和未舍入结果](research/tables/matched.csv)

## 为什么均方误差与绝对误差给出不同判断？

平方损失给大误差更高的权重。在同一个点，先把四段有符号误差相加，再取绝对值，正负误差可能在相加时抵消。跨点计算 MAE 时，各点误差已取绝对值，MAE 至少等于平均误差的绝对值。华北 2024 年这次起报，评分点的平均观测变化为 **−47.215 毫米**，F.LM 却预测 **+22.353 毫米**。区域偏差的平方占当次净位移均方误差的 91.80%。当误差几乎都同号时，保持均值的局地调整很难降低 MAE。

![四次起报的平均观测与平均预测，华北 2024 年两者方向相反。](research/figures/bias.svg)

该次有 18,956 个点历史完整，两种修正都保持了这些点的均值。能评分的只有 18,941 个点。在报告精度内，极小的 MAE 改善与评分子集上绝对偏差的变化一致，无法据此确认实际测量价值。这项事后分析解释了误差结构，区域偏差的物理来源仍待研究。[损失分解](research/DIAGNOSTICS.md) · [均方误差构成](research/figures/04_errors.svg)

## 原定主判据有多严格？

用过去八段增量预测未来四段，每段 90 天。分别计算 360 天增量之和的 MAE 和四段各自 MAE 的平均值。每个地区都要求在两次后期起报、两项指标上对每一个参照的改善都超过 10⁻¹⁰ 毫米。这个门槛用于处理数值精度，实际意义需要另行评估。

| F.LM 对 46 个参照 | 胜 | 负 | 平 | 主判据 |
|---|---:|---:|---:|---|
| 华北平原 · 垂向估计 | 104 | 80 | 0 | 未通过 |
| 马兰德 · 降轨视线向 | 118 | 66 | 0 | 未通过 |
| 全部比较 | 222 | 146 | 0 | 未通过 |

只有四个参照在八项比较中全部输给 F.LM。368 项比较共享日期、预测和点位，彼此相关。前面仅更换局地修正的对照回答的是更窄的问题。[逐项对照表](research/tables/contrasts.csv) · [逐参照图](research/figures/02_primary.svg)

**解释边界。** 两地用固定产品分别拟合并回测，但共享开发决策。部分用于开发的华北结果在马兰德后期起报日之后才可得。方案在项目内部冻结，没有公开预注册时间戳。F.LM 将岭回归与两个神经网络修正项结合，消息槽重复本点历史，同时保留几何和分组统计。另做的真实邻居替换针对 F.L。主实验不能证明真实邻居或注意力有独立贡献，也不能由此断言它们普遍无效。实时预测和跨区迁移尚未验证。[次级对照](research/figures/03_secondary.svg) · [报告第 3–7 节](research/report.md) · [数据说明](SOURCES.md)
