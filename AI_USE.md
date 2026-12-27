# How AI was used in this study

[中文说明](#研究中的人工智能使用说明) · [Technical report, section 11.3](research/report.md) · [Research ledger](research/evidence.csv) · [Read the results](research/README.md)

**OpenAI Codex and AI subagents took part throughout this research.** Their work extended to experimental design, software, execution, interpretation and writing. The project grew out of an existing displacement forecasting implementation. The project lead provided that implementation, chose the research priorities, set limits on data use, decided when to open the temporal evaluation and chose open research as the goal. The record does not identify every underlying AI model version across the development history.

| Part of the work | What the AI tools did | What a reader can inspect |
|---|---|---|
| Questions and prior work | Searched and screened literature, proposed hypotheses, controls and possible explanations, and drafted protocol text. | [Methods](METHODS.md), report sections 2–5 and numbered sources. Development choices preceded the local freeze. |
| Experiments | Investigated leakage, wrote and refactored data, model and scoring code, coordinated runs and checked execution records. | [Frozen protocol](insar_stformer/protocol.json), [implementation](insar_stformer/workflow.py), [validation history](VALIDATION.md). |
| Analysis and visualization | Wrote calculations, proposed error decompositions and interpreted results. Wrote the programs that produce the figures, tables and offline report. | [Calculation definitions](research/DIAGNOSTICS.md), [tables](research/build.py), [vector graphics](research/graphics.py) and [offline report](report.py). |
| Communication and checks | Drafted and revised text in both languages, prepared citations and automation, and reviewed author-masked copies in separate contexts. | [Report](research/report.pdf), [Chinese summary](research/SUMMARY.zh.md), [CI](ci/README.md) and [version notes](RELEASE_NOTES.md). |

## Where the numbers came from

The forecasting model under evaluation is a small spatiotemporal network combined with ridge regression. Its scores come from programmatic comparisons with two fixed InSAR products. Synthetic inputs were used separately to exercise software and compare devices. No synthetic observation substitutes for an observed target in the reported field results. The plots use stored aggregates and drawing code. The development ledger includes historical summaries for which this package does not supply the original run records.

The original all-controls criterion failed in both regions. The later loss accounting helps explain that outcome and did not alter the candidate or its decision rule. The four later dates are already known.

## Review and responsibility

Separate AI tasks examined forecasting methods, InSAR interpretation and data consistency on author-masked material. They share potential model limitations. This is internal review. No external peer review or independent team replication is claimed. AI tools receive no authorship or contributor credit. The human author is responsible for this release, including the code, figures, references and interpretation.

## 研究中的人工智能使用说明

本研究从已有的地表位移预测工程出发。项目负责人提供原工程，选择研究方向，确定数据使用边界和时间留出的开启条件，并决定以开放研究为目标。研究全程大量使用 OpenAI Codex 及其 AI 子任务。各阶段所用的底层模型版本未完整留存。

- **研究设计**　AI 参与检索和筛选文献，提出假设、对照和可能的解释，起草实验协议。早期探索影响了最终假设的选择。
- **程序与实验**　AI 排查数据泄漏，编写和重构数据处理、模型、训练及评分程序，调度实验并核查运行记录。
- **分析与制图**　AI 提出误差分解思路、编写计算和绘图程序、分析结果。技术报告中的实测结果来自固定 InSAR 产品上的程序计算，图表从已记录的汇总量生成。软件测试和跨设备比较另用合成输入。早期研究台账中有些记录只有历史摘要。
- **写作与审查**　AI 参与中英文文稿、引用整理、持续集成和修订。不同上下文中的 AI 子任务对去署名材料分别检查预测方法、InSAR 地学解释及数据一致性。它们可能共有盲点，这项内部检查不能代替外部同行评审。

受评的预测网络与用于研究辅助的生成式 AI 分属不同环节。两地均未通过原主判据。事后误差分析没有改变模型和判定规则。四次后期起报的结果已经查看。项目尚未经外部同行评审或独立团队复现。AI 工具不列为作者或贡献者。本版由自然人作者负责，包括代码、图表、引用和研究解释。
