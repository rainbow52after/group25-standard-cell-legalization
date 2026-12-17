# Group 25 — Standard Cell Legalization

ICCAD 2017 Problem C，第二名公开实现的 B0 复现实验。小组仓库保存构建、运行和评测代码。上游源文件、静态库、原始算例及生成文件在本地单独保存。

- 上游：[Cad_Contest_C](https://github.com/jojojojojojojojojojo/Cad_Contest_C)，提交 `cef58c8c4438767d584ce6ba6e5c094ff684223a`。
- 首个算例：`benchmarks/fft_a_md2`，含 `tech.lef`、`cells_modified.lef`、`placed.def` 和 `placement.constraints`。
- 环境：Ubuntu 或 WSL、x86-64、GCC/G++、Bash、Python 3。构建用上游的 `lib/lefdef` 静态库，保留断言，B0 算法源码按上游使用。

在 Ubuntu 或 WSL 终端执行：

```bash
git clone https://github.com/jojojojojojojojojojo/Cad_Contest_C.git ../Cad_Contest_C
git -C ../Cad_Contest_C checkout cef58c8c4438767d584ce6ba6e5c094ff684223a
bash scripts/build-b0.sh ../Cad_Contest_C
bash scripts/run-b0.sh ../Cad_Contest_C/benchmarks/fft_a_md2
python3 scripts/check-fft-a-md2.py ../Cad_Contest_C/benchmarks/fft_a_md2 runs/b0/fft_a_md2/legalized.def
```

结果在 `runs/b0/fft_a_md2/`：输出 `legalized.def`、运行日志、输入校验值。每次重跑指定新的结果目录。输出 DEF 需要单独检查，运行退出码不能作为合法性结论。

正式计时请把输入和结果目录放在 WSL 原生文件系统中，例如在 Ubuntu 的家目录下克隆两个仓库。若项目已经位于 `/mnt/c`，也可以把算例复制到原生目录，再把该路径和原生结果路径作为 `run-b0.sh` 的两个参数。

## 首次复现记录

在 Ubuntu 22.04 WSL2、GCC 11.4.0、`OMP_NUM_THREADS=1` 下编译并运行。源码采用固定的上游版本。构建跳过旧的 Qt Makefile，并通过非 PIE 链接选项支持上游静态库。输入与上游 Git 对象逐一核对。

| 项目 | 结果 |
| --- | ---: |
| 实例总数 | 30,631 |
| 可移动单元数 | 30,625 |
| 有可移动单元参与的重叠对 | 0 |
| 越界、偏离 row/site 的可移动单元 | 0 |
| 全部可移动单元平均位移 | 0.47159 行高 |
| 最大位移 | 34.5495 行高 |
| WSL 原生目录单次墙钟时间 | 1.508 秒 |

独立检查还确认了实例类型、固定单元和 DEF 的非实例段（包括网表）保持一致。WSL 原生目录复跑与 Windows 挂载盘首跑的 DEF 逐字节一致。原版程序报告 P/G 对齐错误为 0。独立脚本当前仅覆盖 `fft_a_md2` 的几何检查和一致性检查，未独立验证 P/G、HPWL 或布线相关规则。以上耗时是一次复现记录。
