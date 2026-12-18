# B1: Multi-row feasible interval intersection

第25组 VLSI CAD 课程项目（ICCAD 2017 Problem C）  
组员 A 的阶段性交付说明，2026-12-18

本文仅介绍 B1 子模块，不替代项目 README。交付目标为[第25组共享仓库](https://github.com/rainbow52after/group25-standard-cell-legalization)的独立分支 `feat/b1-intervals`（拟通过网页上传；实际分支以上传结果为准）。交付文件 B1_V1_V2.patch、B1_README.md、B1_timing.csv 和阶段性报告放在同一目录。

## 1. 版本与改动范围

基于上游 Cad_Contest_C 提交 `cef58c8c4438767d584ce6ba6e5c094ff684223a` 开发（本地构建基线；正式基线以 C 冻结的版本为准）。

| 本地版本 | 区间求交 | 区间缓存 | 编译宏 |
|---|---|---|---|
| B0 | 关 | 关 | 无 |
| B1 V1 | 开 | 关 | ENABLE_B1_INTERVALS |
| B1 V2 | 开 | 开 | ENABLE_B1_INTERVALS、ENABLE_B1_CACHE |

两个宏默认关闭；不要单独开启缓存宏。V2 是拟交付的 B1 实现，并非组内的 B2（动态最近空隙选择）。组内 B3 为 B1 与 B2 联合配置，尚待集成验证。

### 算法

原 `Placer::get_valid_pos()` 按覆盖行分别调整左右候选位置；遇到碎片区间时，可能遗漏实际可行的公共位置。V1 对每条覆盖行的区间 [l,r] 按单元宽度 w 转换为合法左端点区间 [l,r-w]（仅保留 r-l>=w），排序合并后求所有覆盖行的交集。在交集内按起始行原点和 site step 寻找距原始 x 最近的合法 site（并列取右），无候选时返回 DBL_MAX。只对多行单元启用新路径；单行单元仍走原逻辑。

反例：两行单元宽 w=2、原始 x=11、site step=1、原点=0。第一行区间 [0,10]、[12,18]、[30,40]；第二行 [20,25]、[32,45]。公共左端点区间为 [32,38]，正确落点为 32；原函数在该构造例中返回 DBL_MAX。

V2 将公共左端点区间缓存于 IntervalCache 中，键为 (起始行号, 覆盖行数, 单元宽度)。不缓存最终 x；不同目标 x 仍分别选最近 site。clear() 与 set_intervals() 时使缓存失效，避免跨区域或区间重建后复用旧结果。缓存为空的交集也是合法的查询结果。Renew_All_Position() 输出命中、未命中、峰值条目数及命中率。

B1 的职责仅为固定障碍、边界、fence 对应的静态区间；不替代动态单元空隙选择、PG 对齐检查或其他合法化逻辑。

### 涉及文件

| 文件 | 作用 |
|---|---|
| `src/placer/b1_intervals.h` | 左端点区间转换、求交、site 搜索、IntervalCache |
| `src/placer/placer.h` | 条件编译的缓存成员 |
| `src/placer/placer_2.cpp` | get_valid_pos() 接入；clear()/set_intervals() 失效；Renew_All_Position() 输出统计 |
| `tests/test_b1_intervals.cpp` | V1 独立单元测试 |
| `tests/test_b1_cache.cpp` | V2 缓存单元测试 |
| `tests/eval_displacement.py` | B0 与实验版 DEF 位移比较（按高度分组） |

## 2. C 如何从 B0 得到 B1 V2（集成操作）

### 2.1 来源及版本

| 本地提交 | 分支 | 用途 |
|---|---|---|
| cef58c8 | local/b0-repro | A 的上游原始基线 |
| 29a767b | local/b1-intervals | V1：区间求交 |
| 2061788 | local/b1-cache | V2：缓存，拟作为小组 B1 最终实现 |

上述提交已在 A 的本地仓库形成独立历史，提交前两套单元测试通过。小组仓库截图中的本地 baseline-b0 为 248fdfe，与 A 的上游基线不同；未核实远程最新状态。交付补丁由 A 在本地执行以下命令生成：

```bash
git format-patch --stdout --full-index --binary \
    local/b0-repro..local/b1-cache > B1_V1_V2.patch
```

补丁包含两个按顺序应用的提交及全部六个文件的净修改，不是整套源代码。C 从小组仓库对应交付分支下载该文件（Raw / 下载原始文件，而非网页 HTML）。不要把补丁直接当成可执行文件，也不要把整个 placer_2.cpp 替换掉。

### 2.2 应用补丁

下列命令必须在 C 实际编译 B0 的 **Cad_Contest_C 源码 Git 仓库**中执行，而不是仅存放实验说明和脚本的小组项目仓库（若小组仓库确实包含完整源码则可直接使用）。确认 B0 可复现，工作区无未提交修改。若有修改，先由 C 自行保存后再继续。先在独立集成分支上试验，不直接改 master。

```bash
# 按 C 的实际路径修改下面两个变量；补丁的路径必须为真实文件路径。
SRC="$HOME/Cad_Contest_C"
PATCH="/path/to/B1_V1_V2.patch"
cd "$SRC"
git status --short
git rev-parse --short HEAD
git ls-files src/placer/placer_2.cpp src/placer/placer.h test.pro
```

确认上述三个源码/构建文件存在并被 Git 跟踪，当前 HEAD 为 C 认可的 B0 提交。如果当前工作区干净且站在正确基线上，选择一个尚未存在的分支名：

```bash
git switch -c integration/b1-v2
git am --3way "$PATCH"
git log --oneline -3
git status --short
```

成功后应新增两条提交，保留原提交说明；移植后的哈希可能不同。若遇冲突，不要覆盖组员 C 的构建修复或 B2 逻辑。由 A、C 协商解决后 `git add <冲突文件>`、`git am --continue`；若无法处理，`git am --abort` 可撤销本次未完成的补丁应用。此流程尚未在 C 的实际 B0 上验证。若 C 的源码不是 Git 仓库，请先在独立副本中建立经认可的源码基线再应用。

### 2.3 编译及验证

在下述构建说明中，将 ROOT 改为 C 的真实源码目录，并为各配置使用全新的构建目录（若已有同名目录，先备份或选新的目录名）。C 的原有编译兼容性修复优先保留；本地 qmake -no-pie 仅是已验证的构建方式。启用两个宏得到 B1 V2，只启用区间宏得到 V1，两宏关闭得到 B0。集成后重新运行单元测试、两例 B0/B1 V2 对照及完整合法性检查，确认关闭宏时复现 C 的 B0，V2 缓存统计实际输出。之后再合入 B2，完成统一实验。

## 3. 构建环境

已试跑：Windows + WSL2 Ubuntu，Qt 5（qmake）、GCC 13.3、C++11、OpenMP；运行固定单线程 `OMP_NUM_THREADS=1`。以下命令在 WSL Bash 中执行；路径与本地试验一致，其他机器自行修改 ROOT。依赖上游 `test.pro`、LEF/DEF 解析库及 Qt 开发环境。保留原程序断言设置，**不要增加 -DNDEBUG**（原程序部分放置操作在 assert 表达式中）。使用独立构建目录防止宏配置及旧对象混淆。

在包含 V2 源码的工作树上可利用宏构建三种配置；推荐集成后从同一冻结提交重新构建并与历史结果核对。

```bash
ROOT=/mnt/e/EDA_final/Cad_Contest_C

mkdir -p "$HOME/cad-b0-build" "$HOME/cad-b1-build" "$HOME/cad-b1-v2-build"

# B0
(cd "$HOME/cad-b0-build" &&
 qmake -qt=5 -o Makefile "$ROOT/test.pro" "QMAKE_LFLAGS+=-no-pie" &&
 make -j2)

# V1
(cd "$HOME/cad-b1-build" &&
 qmake -qt=5 -o Makefile "$ROOT/test.pro" "QMAKE_LFLAGS+=-no-pie" \
 "DEFINES+=ENABLE_B1_INTERVALS" &&
 make -j2)

# V2
(cd "$HOME/cad-b1-v2-build" &&
 qmake -qt=5 -o Makefile "$ROOT/test.pro" "QMAKE_LFLAGS+=-no-pie" \
 "DEFINES+=ENABLE_B1_INTERVALS" "DEFINES+=ENABLE_B1_CACHE" &&
 make -j2)
```

若已有历史构建结果，请先备份；切换源码版本或编译宏后，使用新的构建目录或执行 `make clean` 再构建。检查对应 Makefile 中的 DEFINES 和可执行文件 `cada041`，不要把旧二进制误认为最新产物。

## 4. 测试与运行

### 4.1 单元测试（在 V2 源码下）

```bash
cd "$ROOT"
g++ -std=c++11 -Wall -Wextra tests/test_b1_intervals.cpp -o "$HOME/cad-b1-interval-test"
"$HOME/cad-b1-interval-test"
g++ -std=c++11 -Wall -Wextra tests/test_b1_cache.cpp -o "$HOME/cad-b1-cache-test"
"$HOME/cad-b1-cache-test"
```

历史结果：`All 8 B1 tests passed.`；`All B1 cache tests passed.`。提交后建议重新执行两项测试。

### 4.2 两例试跑

下列脚本依次跑 2 个 benchmark × 3 种配置，每次输出 DEF 和日志，另存至新目录而非覆盖历史结果。检查返回码、SUCCESS 和 DEF 是否非空；这不代替独立合法性评估。

```bash
(
  ROOT=/mnt/e/EDA_final/Cad_Contest_C
  OUT=$(mktemp -d "$HOME/cad-b1-repro.XXXXXX")
  for CASE in fft_a_md2 pci_bridge32_a_md1; do
    BENCH="$ROOT/benchmarks/$CASE"
    for VER in B0 B1 V2; do
      case "$VER" in
        B0) BUILD="$HOME/cad-b0-build" ;;
        B1) BUILD="$HOME/cad-b1-build" ;;
        V2) BUILD="$HOME/cad-b1-v2-build" ;;
      esac
      { time OMP_NUM_THREADS=1 "$BUILD/cada041" \
        -tech_lef "$BENCH/tech.lef" \
        -cell_lef "$BENCH/cells_modified.lef" \
        -input_def "$BENCH/placed.def" \
        -placement_constraints "$BENCH/placement.constraints" \
        -output_def "$OUT/${CASE}_${VER}.def"; } \
        2>&1 | tee "$OUT/${CASE}_${VER}.log"
      rc=${PIPESTATUS[0]}
      if [ "$rc" -ne 0 ] || \
         ! grep -Fq 'SUCCESS !!' "$OUT/${CASE}_${VER}.log" || \
         [ ! -s "$OUT/${CASE}_${VER}.def" ]; then
        echo "FAILED: $CASE $VER (exit $rc)" >&2
        exit 1
      fi
    done
  done
  for CASE in fft_a_md2 pci_bridge32_a_md1; do
    if cmp -s "$OUT/${CASE}_B1.def" "$OUT/${CASE}_V2.def"; then
      echo "$CASE: IDENTICAL"
    else
      echo "$CASE: DIFFERENT (investigate)"
    fi
    python3 "$ROOT/tests/eval_displacement.py" \
      "$ROOT/benchmarks/$CASE/placed.def" \
      "$ROOT/benchmarks/$CASE/cells_modified.lef" \
      "$OUT/${CASE}_B0.def" "$OUT/${CASE}_V2.def"
  done
  grep -E 'B1 CACHE|SUCCESS|Total Time|real' "$OUT"/*.log
  echo "Results: $OUT"
)
```

评测脚本统计可移动单元曼哈顿位移 / 行高（H），Change(%)=(实验版均值/B0均值-1)*100，负值表示位移下降。V1 与 V2 应分别和 B0 对照；在之前两例的 DEF 字节级一致条件下，二者位移结果相同。

## 5. 已获得的阶段性结果

两例均通过原程序内部合法性检查，V1/V2 输出 DEF 字节级一致。B0 与 V1 另做过几何检查（重叠、边界、行/site、固定单元及 PCI fence）；V2 与 V1 一致。尚未完成官方或全规则评测。

| Benchmark | 多行平均位移 B0→V2 (H) | 全部平均位移 B0→V2 (H) | 全部最大位移 B0→V2 (H) |
|---|---|---|---|
| fft_a_md2 | 0.733227→0.732715 (-0.070%) | 0.471591→0.471605 (+0.003%) | 34.5495→34.5495 |
| pci_bridge32_a_md1 | 0.953458→0.923146 (-3.179%) | 0.740119→0.736391 (-0.504%) | 52.9325→48.9325 |

下表为 B1_timing.csv（3 轮，轮换执行顺序，18 条记录）中 Legalization CPU 耗时的算术平均：

| Benchmark | B0 (s) | V1 (s) | V2 (s) | V2 相对 V1 降耗 |
|---|---:|---:|---:|---:|
| fft_a_md2 | 0.277209 | 0.265718 | 0.259895 | 2.19% |
| pci_bridge32_a_md1 | 0.260497 | 0.289339 | 0.245544 | 15.14% |

| Benchmark | Hits | Misses | Hit rate | Peak entries |
|---|---:|---:|---:|---:|
| fft_a_md2 | 9101 | 1152 | 88.7643% | 1152 |
| pci_bridge32_a_md1 | 6907 | 1139 | 85.8439% | 556 |

FFT 的 CPU 中位数仅降低 0.19%，PCI 降低 11.73%；总墙钟时间未一致改善。结果仅代表两例三轮本地实验，不等同于官方评分，也不证明普遍加速。正式实验应保存墙钟中位数及全部原始样本。

## 6. 集成、复现及待完成事项

- A 的 V1/V2 已分别提交，工作区干净。拟通过小组仓库的交付分支分享两个提交的完整补丁；由 C 在实际源码 B0 基线上应用并验证。交付分支的 PR 不等同于已经完成源码集成，不向原上游公共仓库推送。
- B2 也可能修改 placer_2.cpp；不能整文件覆盖。保持两类候选逻辑独立，验证试放与提交一致、宏默认关闭及单开/双开行为。
- 缓存为对象内可变状态，无并发保护；现阶段只验证单线程。任何新的静态区间写入必须同步失效缓存，避免复用旧 fence 或障碍数据。
- C 统一记录输入 SHA-256、源码提交、运行环境、编译参数、完整日志及 DEF。在 8 个公开算例上完成 B0/B1/B2/B3 对照；本地 V1/V2 消融可单列附录。
- 独立评估尚需补充完整 HPWL、P/G 与朝向规则、网表完整性和其他题面约束；无位移阈值时超限数为 N/A。不得将内部 SUCCESS 当作官方通过。
- 随补丁交付 B1_timing.csv 和本 README、阶段性报告。历史 DEF 和日志保留在原有目录即可；不要求 A 重复归档大型输出。正式数据和环境记录由 C 统一维护。

上游项目：https://github.com/jojojojojojojojojo/Cad_Contest_C
