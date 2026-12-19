# B0–B3 集成与统一验收

- 上游基线：`cef58c8c4438767d584ce6ba6e5c094ff684223a`。
- B1：组员 A 的 `f6ec004` 交付，采用区间求交和缓存（V2）。
- B2：组员 B 的 `f009d82` 交付，采用最近动态空隙选择及有序搜索。
- B3：上述两项同时开启。集成补丁保存在 `patches/B1-B2.patch`，对固定上游应用；源码、编译库和算例从上游获取。

在 WSL Ubuntu 中执行。将 [README 的上游固定提交](README.md)检出到 `../Cad_Contest_C`。实验脚本将数据和输出放到 WSL 原生目录。

```bash
bash scripts/integration/build.sh ../Cad_Contest_C
# 将构建脚本打印的 Run directory 路径作为第一个参数。
bash scripts/integration/run-matrix.sh /path/to/run-directory smoke
bash scripts/integration/run-matrix.sh /path/to/run-directory full
python3 scripts/integration/collect.py /path/to/run-directory full results
```

`smoke` 跑 `fft_a_md2` 与 `pci_bridge32_a_md1` 各一次，`full` 跑八个算例，每种配置三次，单线程串行执行，每次限时 180 秒，保存墙钟时间。使用新的构建目录复跑同一轮次，避免覆盖已有记录。每组保留日志、DEF、输入校验值和退出状态。

独立检查覆盖输出几何、网表和固定实例保持、适用的 fence，以及位移。P/G 取原程序检查结果。HPWL 以矩形引脚几何的包围盒中心为引脚位置，并按 DEF 朝向变换。该评测未覆盖官方详细布线软约束或官方综合分数。每组只在重复运行的 DEF 一致时复用一次几何检查结果。
