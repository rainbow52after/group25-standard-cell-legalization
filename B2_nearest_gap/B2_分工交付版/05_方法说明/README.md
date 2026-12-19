# 第 25 组 · B2 最近合法空隙选择

**先看反例。** 双行单元宽 10，原始左端为 20。对公共空隙 [10,30) 与 [70,90)，原版规则从右侧选 80，B2 预期选 20，横向位移从 60 降至 0。[坐标表](../01_反例与坐标对照/坐标对照.csv) · [高清 PNG](../06_算法示意图/B2_gap.png)

## 文件索引

- [第一版实现与验证](../02_算法实现与验证/V1_实现与验证.md) 是独立的方法说明，仅含手算与验收条件。
- [期末报告段落和例图](期末报告_B2方法与例图.md) 介绍交付方法、复杂度、两例实测及局限。PNG 可直接插入报告或幻灯片。
- [B2_V2.patch](../03_最终算法代码/B2_V2.patch) 相对原始 B0 生成，包含 4 个源码文件的变化和 1 个测试文件。完整交付 ZIP 另附 code/ 方便阅读。
- [计时原始记录](../04_两例试跑记录/results/timing.csv) 只列同批 B0、B2 V2，每例各 6 轮，单位秒。b2-v2 是交付算法，b0 是基线。各例目录保存输入与输出哈希、预热运行日志、位移对照和独立检查。单个 run.log 的时间不代表中位数。
- [FFT 位移](../04_两例试跑记录/results/fft_a_md2/displacement.txt) · [FFT 检查](../04_两例试跑记录/results/fft_a_md2/check.log) · [PCI 位移](../04_两例试跑记录/results/pci_bridge32_a_md1/displacement.txt) · [PCI 检查](../04_两例试跑记录/results/pci_bridge32_a_md1/check.log) · [复核记录](../04_两例试跑记录/results/tests.log) · [PR 正文](../07_PR说明/PR.md)。

## 复现

环境为 Ubuntu 22.04 x86-64、G++ 11.4、Python 3、Bash、Git。上游为组内标注的 Cad_Contest_C 提交 cef58c8c4438767d584ce6ba6e5c094ff684223a 对应的源码压缩包，本地 ZIP 不带 Git 历史。使用原有 lib/lefdef 静态库，保留断言，固定 OMP_NUM_THREADS=1。在 WSL 的 Linux 文件系统内运行以减少跨文件系统 I/O 波动。

在 03_最终算法代码 目录执行。下例假设已有 ~/cad/B0 与小组 scripts 生成的 B0 结果。复制到新目录，避免修改原始工程。

```bash
set -euo pipefail
PKG="$PWD"
SRC=$(mktemp -d "$HOME/cad/b2-repro-XXXXXX")
cp -a "$HOME/cad/B0/." "$SRC/"
(cd "$SRC" && git apply --check "$PKG/B2_V2.patch" && git apply "$PKG/B2_V2.patch")
g++ -O2 -std=c++11 "$SRC/tests/test_b2_fast.cpp" -o "$SRC/test-b2"
"$SRC/test-b2"
bash scripts/build-b2-v2.sh "$SRC"
for c in fft_a_md2 pci_bridge32_a_md1; do
  d="$SRC/benchmarks/$c"
  run="$SRC/results/$c"
  bash scripts/run-b2-v2.sh "$d" "$run"
  cmp "$run/inputs.sha256" "$PKG/../04_两例试跑记录/results/$c/inputs.sha256"
  (cd "$run" && sha256sum -c "$PKG/../04_两例试跑记录/results/$c/def.sha256")
  checker=check-fft-a-md2.py
  if [ "$c" = pci_bridge32_a_md1 ]; then checker=check-b2-pci.py; fi
  python3 "scripts/$checker" "$d" "$run/legalized.def"
  python3 scripts/eval-b2.py "$d/placed.def" "$d/cells_modified.lef" \
    "$HOME/cad/group25/runs/b0/$c/legalized.def" "$run/legalized.def"
done
```

