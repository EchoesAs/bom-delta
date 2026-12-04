![bom-delta，示例中垫圈由 4 个增至 6 个，另有一项新增和一项移除](assets/overview.png)

# 两版 BOM 改了哪些料号？

按料号汇总两版 CSV 的数量，再列出新增、移除和用量变化。表格重排、同一料号拆到多行，都能得到一致的比较结果。

## 试跑一次修订

在仓库目录运行以下命令。需要 Python 3.11 或更高版本，仅使用标准库。

```bash
python bom_delta.py --demo
```

```text
PART       STATUS    OLD  NEW  DELTA
M4-WASHER  changed     4    6      2
PAD-03     added       -    2      2
SEAL-M     removed  0.75    -  -0.75
```

新版把 `M4-WASHER` 拆成了两行，数量分别为 4 和 2。旧版合计 4 个，所以需要多备 **2 个**。表里的 `-` 表示该版没有这个料号，数量为零的料号会显示为 `0`。

<details>
<summary>展开这次修订的两份输入 CSV</summary>

**旧版**

```csv
part,qty
BRK-04,1
M4-WASHER,4
SEAL-M,0.75
```

**新版**

```csv
part,qty
BRK-04,1
M4-WASHER,4
M4-WASHER,2
PAD-03,2
```

</details>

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

[![GitHub Actions 测试状态](https://github.com/EchoesAs/bom-delta/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/EchoesAs/bom-delta/actions/workflows/tests.yml)

`python -m unittest discover -v` 覆盖重复行、精确小数、编码、异常输入和命令行退出码。

这套输出借鉴了按键对照 CSV 修订的思路，另外实现了料号聚合与数量差值。通用的逐行比较可看 [csv-diff](https://github.com/simonw/csv-diff)。

[命令行源码](bom_delta.py) · [测试用例](test_bom_delta.py) · [工程工具首页](https://github.com/EchoesAs)
