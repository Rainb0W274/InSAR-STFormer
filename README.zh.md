# InSAR-STFormer

[English](README.md) · **[核心发现与图解](KEY_FINDINGS.md#zh)** · [技术报告](research/report.pdf) · [中文摘要](research/SUMMARY.zh.md) · [数据表](research/README.md) · [研究记录](research/evidence.csv) · [AI 使用说明](AI_USE.md) · [引用](CITATION.md)

## 局地预测更准，360 天净位移误差却未稳定下降

**华北平原和马兰德均未通过原定主判据。** 四次后期起报中，有 **三次** 仅重复历史增量中位数，净位移的平均绝对误差（MAE）就低于冻结候选。

另做一组对照，固定背景和块间预测，将局地修正从 F.G 换成 F.LM。对三个种子取平均后，四次起报的块内和总体均方误差都下降了。净位移 MAE 只在两次起报中下降，其中一次仅降 **0.000052 毫米**。

![比较 F.G 和 F.LM。四次起报的块内均方误差都下降，净位移 MAE 在华北两次下降、在马兰德两次上升。](research/figures/overview.svg)

只有华北第一次起报的净位移 MAE 改善区间完全高于零。区间由同一次起报的空间分块重抽得到。[四次起报与不确定性](KEY_FINDINGS.md#zh) · [原始汇总数值](research/tables/matched.csv)

### 候选在哪些对照上占优？

候选 F.LM 在八项比较中都优于自己的残差岭回归背景 F。在 46 个参照中，只有 **4 个** 在全部起报和两个指标上都输给 F.LM。全部主比较合计 **222 胜、146 负、0 平**。这些比较重复使用了点位、日期和方法。[逐项结果](research/tables/contrasts.csv) · [冻结判据](METHODS.md)

研究用过去八段 90 天位移增量和点位几何关系，预测未来四段，分别评价四段之和与每段增量。华北产品提供垂向估计，伊朗马兰德产品提供降轨视线向位移。两个固定产品分别回测，尚未验证实时预测或跨区迁移。

InSAR-STFormer 是 InSAR Spatiotemporal Transformer 的简称。F.LM 将两个神经网络修正项与岭回归结合。消息槽重复本点历史，主比较不能单独识别真实邻居消息或注意力机制的贡献。[对照与边界](KEY_FINDINGS.md#zh) · [均值对照图](research/figures/bias.svg) · [误差分解](research/DIAGNOSTICS.md)

## 按目的选择入口

| 目的 | 需要什么 | 能检查什么 |
|---|---|---|
| 复核下方结果 | Python 标准库和随包汇总 | 重建比较及判定，程序成功与 H4 未通过可以同时成立 |
| [重绘科研图](research/README.md) | 同一份汇总和标准库 | 不读取观测即可重建矢量图与表 |
| [跑合成实验](#合成实验) | 锁定的 CPU 环境 | 在人工输入上检验读取、拟合和评分流程 |
| [重放实测结果](#获取实测原件并复现) | 固定原件和参考 GPU 环境 | 验证已见的同区回测，不能恢复盲态 |

**研究发行版 1.0.0** · Python 包 `insar_stformer` 0.19.0 · 模型类 `InSARSTFormer`。本次更新研究材料，保留已验证的计算程序和依赖锁。[版本说明](RELEASE_NOTES.md) · [验证记录](VALIDATION.md) · [持续集成](ci/README.md)

## 先用一条命令看结果

使用 Python 3.11 标准库即可复核两阶段的种子均值和 944 项主次级比较。下列命令会生成一张中英对照的离线结果页，无需下载观测或安装训练环境。

```sh
python -I -B report.py --html results.html
```

这一步只复核随包汇总。完成重新训练后，可用 `python -I -B report.py --run runs/本次目录名 --html rerun.html` 查看本次结果。图表文件必须是运行目录之外的新文件。

## 合成实验

解压到单独的目录，在该目录打开终端，准备好 [uv](https://docs.astral.sh/uv/)。包内锁定 Python 3.11.15 和依赖。初次安装需要网络或本机缓存。已有 Python 时可以先用第一条命令核对解压后的发行包清单。仓库和发行包都附带 MANIFEST.json。清单能核对文件一致性，来源可信性仍须另行确认。合成演练不下载观测，也不依赖原工程。

```sh
python -I -B verify.py
uv run --frozen --extra cpu python -I -B test.py
uv run --frozen --extra cpu python -I -B run.py
```

最后一条会生成两种模拟原生格式，重新训练全部方法，再按两组四窗流程预测和评分。安装完成后，可以在 `uv run` 后加 `--offline` 禁止 uv 下载。运行时从 `runs/` 找本次新目录。也可在命令末尾加 `--out` 指定尚未存在的目录。

## 检查跨硬件差异

可将相同版本的两个完整合成输出目录放在一起比较。下面的 GPU 命令仅适合与锁定 cu121 轮包兼容的 Windows NVIDIA 显卡。也可用两台设备各自产生的 CPU 合成目录。

```sh
uv run --frozen --extra cpu python -I -B run.py synthetic --out runs/cpu
uv run --frozen --extra cu121 python -I -B run.py synthetic-cuda --out runs/gpu
python -I -B -S -X utf8 compare.py runs/cpu runs/gpu --out comparison.json
```

比较器先检查版本、日志、阶段顺序、样本和标签的 140 个合成数组摘要。不同输入会被拒绝。通过后核算损失、预测组摘要、误差差值和胜负换向，不会按设备调阈值。[实测记录](VALIDATION.md) · [逐项表](portability.csv)

非参考 CUDA 的 `synthetic-cuda` 只跑合成。`portable-cuda` 仅允许真实开发窗。两者 PyTorch 显存分配上限为 50%，不满足 CUDA 要求时停止，不会回退到其他设备。

## 获取实测原件并复现

请先阅读[原件使用说明](SOURCES.md)。参考模式限定 Windows x86-64、RTX 4080、PyTorch 2.5.1+cu121、CUDA 12.1、cuDNN 90100。核对硬件后，用下面一条命令取回缺失原件、从零拟合、重放开发结果，在开发核对通过后重放后期四窗。

```sh
uv run --frozen --extra cu121 python -I -B run.py replay --download
```

| 目的 | 操作 |
|---|---|
| 只下载与验真 | `python -I -B run.py sources --download` |
| 离线核对现有原件 | `python -I -B run.py sources --data downloads` |
| 指定镜像 | 将 `--download` 换成 `--data` 和镜像根目录的绝对路径 |
| 在本机 GPU 做合成演练 | `uv run --frozen --extra cu121 python -I -B run.py synthetic-gpu` |
| 参考环境只跑开发四窗 | 将主命令中的 `replay` 换成 `development` |
| 其他硬件尝试 CPU 开发重放 | `uv run --frozen --extra cpu python -I -B run.py portable --download` |
| 核对某次运行的文件哈希 | `python -I -B verify.py --run runs/本次目录名` |

CPU 真实开发模式会报告与参考结果的差异，不对后期四次起报评分。CPU 依赖锁覆盖 Windows x86-64、Linux x86-64 和 Apple Silicon。本地已在 Windows 与 WSL2 下的 Linux 实测合成流程。三个系统的托管任务和复核方法见[持续集成说明](ci/README.md)。CPU 和 GPU 环境可分别建在两个目录，避免 uv 每次切换时重新同步不同版本的 PyTorch。

两份原件共 554,513,636 字节，另为 CUDA 安装、依赖缓存和输出留出数 GB 空间。离线原件不解压，按以下相对路径保存。

```text
downloads/ncp/InSAR_Deformation.zip
downloads/marand/079D_05210_131313.cum.h5
```

华北从 Figshare 获取。马兰德从 CEDA 分段下载并检查每段范围。整件同时核对文件长度、MD5 与 SHA-256。遇到文件不符会报错，不自动改用新版本或覆盖已有文件。下载中断会留下未采信的 `.part`。新调用重新传输。下载盘需要支持硬链接，或自行放好两个原件。

## 如何判断是否成功

- 运行完成应有 `complete.json`。若有 `failed.json`，先查看终端错误和最后一条事件记录。失败目录不复用，中断时可能只有部分记录。
- `environment.json` 记录环境和源码指纹，`sources.json` 记录输入。编号事件逐次记录取数、拟合、预测封存、联合核验和评分。两份 `*-losses.json` 保留各个神经分支的每步损失。
- `validation-*` 对应既有开发窗，`test-*` 对应已见后期窗。每组 `methods.csv` 有 204 行，`contrasts.csv` 区分 368 项主比较和 104 项次级比较。增益为对照误差减候选误差。次级中有 32 项重复，不能当作新增独立证据。
- `windows.json` 包含每个种子的误差、覆盖、分解和重抽摘要。`comparison.json` 的 `matched` 表示与旧记录的数值和方向一致性。`decision.json` 的 `conjunction` 记录假设判定。合成生成的判定仅检查程序。
- 运行输出只保留点序和预测的摘要。使用 `--download` 时，两个公开产品的完整原件会留在数据目录。程序没有加载旧权重、用开发窗更新、改变起报或选择空间预留的开关。整件下载、哈希和底层解压会接触研究范围外的存储字节。计算只提取冻结核心区的批准时间片。上游反演是否用到未来观测尚无法排除，不能据此宣称实时可用。

## 范围、AI 参与和使用许可

本版包含冻结 H4 的完整训练与评价路径。早期搜索、旧工程和原盲测保管过程保留在研究档案中。固定档案的同区回测无法确证历史在线表现或跨区泛化。

研究大量使用 OpenAI Codex 及 AI 子任务辅助研究设计、编程、实验执行、分析、制图、内部检查和写作。图表由程序从已记录的汇总量生成。项目尚未经过外部同行评审或独立团队复现。[完整披露](AI_USE.md)

原创代码采用 [MIT](LICENSE)，原创报告与图表采用 [CC BY 4.0](RIGHTS.md)。[数据产品](SOURCES.md)遵循各自条款。请分别引用[研究发行版](CITATION.md)与原始数据产品。
