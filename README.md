# bom-delta

核对两版物料清单里新增、移除和改量的料号。同一料号分散在多行时先汇总，所以拆行和重排行都不会报出用量变化。

## 试跑

在仓库目录用 Python 3.11 或更高版本运行。仅使用标准库。

```bash
python bom_delta.py --demo
```

```text
PART       STATUS    OLD  NEW  DELTA
M4-WASHER  changed     4    6      2
PAD-03     added       -    2      2
SEAL-M     removed  0.75    -  -0.75
```

例子里新版有两行垫圈，分别为 4 个和 2 个。旧版有 4 个，因此差量是 2。

## 核对自己的 CSV

```bash
python bom_delta.py old.csv new.csv
python bom_delta.py old.csv new.csv --part-column 料号 --qty-column 数量
python bom_delta.py old.csv new.csv --json --check
```

| 输入约定 | 处理方式 |
| --- | --- |
| 表头 | 默认读取 `part,qty`。两份文件使用同一组列名，其他列可保留。 |
| 分隔与编码 | 默认逗号、UTF-8，兼容 UTF-8 BOM。制表符用 `--delimiter tab`，分号用 `--delimiter semicolon`，简体中文旧导出可用 `--encoding gb18030`。 |
| 料号 | 去除首尾空白，保留大小写和前导零。`001` 与 `1` 是两个料号。 |
| 数量 | 支持非负整数和以点为小数点的十进制数，精确求和。每个料号在两版中应使用相同单位。 |

`--json` 输出十进制字符串，缺失的一侧用 `null`。正常输出返回 0，启用 `--check` 时差异返回 1，输入错误返回 2。适用于已经展开的单层物料清单，比较范围是料号及总量。

## 验证与参考

`python -m unittest discover -v` 覆盖重复行、精确小数、编码、异常输入和命令行退出码。

这套输出借鉴了按键对照 CSV 修订的思路，另外实现了料号聚合与数量差值。通用的逐行比较可看 [csv-diff](https://github.com/simonw/csv-diff)。
