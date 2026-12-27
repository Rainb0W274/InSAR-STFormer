# InSAR-STFormer · 为什么局地改善未必降低 360 天预测误差

**InSAR-STFormer** 是 InSAR Spatiotemporal Transformer 的简称，中文为 InSAR 时空 Transformer。Python 包名为 `insar_stformer`，模型类为 `InSARSTFormer`。本文评价的候选 F.LM 组合了神经网络和回归分量。

[技术报告](research/report.pdf) · [中文摘要](research/SUMMARY.zh.md) · [61 条研究记录](research/evidence.csv) · [矢量图与数据表](research/README.md) · [持续集成](ci/README.md)

![四窗块内平方误差均下降，净量 MAE 只有两窗改善](research/figures/overview.svg)

在相同区域和块间调整下，更换局地分量让四个后期起报的块内平方误差都下降了，但净变化 MAE 只改善了两次。其中一次仅改善约 0.000052 mm，36 块中有 3 块增益超过阈值。汇总未区分其余 33 块中的持平与失利。报告保留了不支持主假设的全部结果。

[英文入口](README.md) · [本机复现记录](VALIDATION.md) · [实验设计与判据](METHODS.md) · [来源及使用条件](SOURCES.md) · [署名和发布状态](CITATION.md)

本项目以开源研究为最终目标，期刊或会议投稿可选。这个候选包可以独立重建冻结的 H4 实验。开发者已看过两地的后期结果，复跑只能验证历史结果。原结论为华北和马兰德均未通过全面优势判据，368 项主比较中改善 222 项、失利 146 项。**程序复现成功和研究假设未通过可以同时成立。**

## 先用一条命令看结果

使用 Python 3.11 标准库即可复核两阶段的种子均值和 944 项主次级比较。下列命令会生成一张中英对照的离线结果页，无需下载观测或安装训练环境。

```sh
python -I -B report.py --html results.html
```

这一步只复核随包汇总。完成重新训练后，可用 `python -I -B report.py --run runs/本次目录名 --html rerun.html` 查看本次结果。图表文件必须是运行目录之外的新文件。

## 第一次运行

解压到单独的目录，在该目录打开终端，准备好 [uv](https://docs.astral.sh/uv/)。包内锁定 Python 3.11.15 和依赖。初次安装需要网络或本机缓存。已有 Python 时可以先用第一条命令核对解压后的候选包清单。仓库和发行包都附带 MANIFEST.json。清单能核对文件一致性，来源可信性仍须另行确认。合成演练不下载观测，也不依赖原工程。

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

CPU 真实开发模式会报告与参考结果的差异，不进入后期四窗。CPU 依赖锁覆盖 Windows x86-64、Linux x86-64 和 Apple Silicon。本地已在 Windows 与 WSL2 下的 Linux 实测合成流程。三个系统的托管任务和复核方法见[持续集成说明](ci/README.md)。CPU 和 GPU 环境可分别建在两个目录，避免 uv 每次切换时重新同步不同版本的 PyTorch。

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
- 点序和预测仅保存摘要。程序没有加载旧权重、用开发窗更新、改变起报或选择空间预留的开关。整件下载、哈希和底层解压会接触研究范围外的存储字节。计算只提取冻结核心区的批准时间片。上游反演是否用到未来观测尚无法排除，不能据此宣称实时可用。

这个版本覆盖冻结实验的完整训练路径。早期探索性搜索、广州旧流程和原盲测保管过程保留在研究档案中。原创代码采用 [MIT](LICENSE)，原创报告与图表采用 [CC BY 4.0](RIGHTS.md)。[署名与引用](CITATION.md)已随包附上。当前为私有审查候选版，尚未登记 DOI 或对外发布。
