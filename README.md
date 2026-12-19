# 第 25 组：多行标准单元合法化

本项目复现 ICCAD 2017 Problem C 第二名公开实现，并比较两项多行候选位置改进。8 个公开算例、4 种配置、每组 3 次，共 96 次同机运行。32 组均通过本项目检查，每组的三次 DEF 完全一致。

| 版本 | 静态多行区间求交＋缓存 | 动态最近空隙 |
| --- | --- | --- |
| B0 | 关 | 关 |
| B1 | 开 | 关 |
| B2 | 关 | 开 |
| B3 | 开 | 开 |

B3 在 7/8 个算例上缩短墙钟时间。8 个算例的耗时中位数之和由 57.96 s 降至 49.96 s（−13.8%）。3 个算例的最大位移变大。完整结果保留 `fft_2_md2` 的退化。

- [实验记录](experiments/实验记录.md) · [结果 CSV](experiments/results.csv) · [逐例检查](experiments/checks/) · [运行环境](experiments/environment.txt)
- [构建与评价说明](INTEGRATION.md) · [算法补丁](patches/B1-B2.patch) · [输入 SHA-256](experiments/inputs.sha256)
- [竞赛题面](https://www.iccad-contest.org/2017/Problem_C/default.html) · [上游源码与算例](https://github.com/jojojojojojojojojojo/Cad_Contest_C)
- 小组交付来源：[B1](https://github.com/rainbow52after/group25-standard-cell-legalization/commit/f6ec004855409cfdb06ff5c1b20290a2daffe534)、[B2](https://github.com/rainbow52after/group25-standard-cell-legalization/commit/f009d820bad0ce029ca1054f8b3f9d28b2b134a3)。

## 快速复现

在 x86-64 Ubuntu 或 WSL 中运行，需要 Bash、Git、G++、Python 3、GNU time 和 curl。下面从 GitHub 下载固定提交的源码和数据。构建脚本会验证归档和输入文件，也接受固定提交的完整 Git 工作树。

```bash
upstream=cef58c8c4438767d584ce6ba6e5c094ff684223a
curl --fail --location --output "Cad_Contest_C-${upstream}.tar.gz" \
  "https://codeload.github.com/jojojojojojojojojojo/Cad_Contest_C/tar.gz/${upstream}"
bash scripts/integration/build.sh "Cad_Contest_C-${upstream}.tar.gz"

# 用上一条命令打印的 Run directory 替换下面的路径
run=/path/to/run-directory
bash scripts/integration/run-matrix.sh "$run" smoke
python3 scripts/integration/collect.py "$run" smoke runs/smoke-check
bash scripts/integration/run-matrix.sh "$run" full
python3 scripts/integration/collect.py "$run" full runs/full-check
```

正式计时使用同一 WSL 原生文件系统。独立检查覆盖重叠、边界、row/site、适用的 fence、固定实例和网表完整性。P/G 采用原程序检查。位移、HPWL 与墙钟时间按统一口径统计。本项目不计算官方综合分数或详细布线规则的评分。

仓库保存小组的算法改动、实验脚本和汇总数据。原实现、编译库和算例由固定的上游版本提供。原 B0 复现记录在 [baseline-b0](https://github.com/rainbow52after/group25-standard-cell-legalization/tree/baseline-b0)。
