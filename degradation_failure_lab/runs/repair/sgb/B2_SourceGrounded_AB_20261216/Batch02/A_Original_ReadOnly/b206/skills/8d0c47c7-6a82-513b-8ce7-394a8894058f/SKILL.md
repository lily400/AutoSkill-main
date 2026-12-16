---
id: "8d0c47c7-6a82-513b-8ce7-394a8894058f"
name: "分币种分摊比例校验"
description: "当付款字段为多币种分摊对象时，校验各币种比例之和是否为 1.0（容差 ±0.001）；不满足则返回 HARD_FAIL 及固定错误信息，满足则保留分摊对象供后续入库。"
version: "0.1.0"
tags:
  - "付款校验"
  - "多币种"
  - "比例一致性"
  - "数值校验"
  - "微技能"
triggers:
  - "付款字段为包含多币种的分摊对象"
  - "需要判断多币种分摊比例是否有效"
examples:
  - input: "分摊对象比例之和为 1.0005"
    output: "校验通过，分摊对象保留入库"
    notes: "在 ±0.001 容差内"
  - input: "分摊对象比例之和为 0.98"
    output: "HARD_FAIL: Split payment proportions must sum to 1.0"
    notes: "超出容差"
---

# 分币种分摊比例校验

当付款字段为多币种分摊对象时，校验各币种比例之和是否为 1.0（容差 ±0.001）；不满足则返回 HARD_FAIL 及固定错误信息，满足则保留分摊对象供后续入库。

## Prompt

仅针对多币种分摊对象执行本微步骤：读取各币种比例，求和并与 1.0 比较，允许 ±0.001 容差。若在容差内，判定通过并将该分摊对象原样保留（以对象形式存入 VRP）；若超出容差，返回 HARD_FAIL，错误信息固定为“Split payment proportions must sum to 1.0”。不要在本步骤中处理安全标记或其他校验。

## Objective

确保多币种分摊比例合法且可入库
## Applicable Signals

- 付款字段为对象且含多个币种
- 存在需校验的分摊比例字段

## Contraindications

- 付款为单一币种或单一数值
- 比例字段缺失且尚未解析

## Intervention Moves

- 对各币种比例求和
- 与 1.0 比较并应用 ±0.001 容差
- 通过则保留分摊对象，失败则返回 HARD_FAIL 及固定错误信息

## Workflow Steps

- 确认付款字段为多币种分摊对象
- 读取各币种比例并求和
- 判断和是否在 1.0 ± 0.001 容差内
- 若通过：将分摊对象以对象形式保留（存入 VRP）
- 若失败：返回 HARD_FAIL，错误信息为“Split payment proportions must sum to 1.0”

## Constraints

- 容差固定为 ±0.001
- 失败时错误信息必须为固定文本
- 通过时须保留原分摊对象结构

## Cautions

- 仅在比例字段已解析后执行
- 不要将本步骤与安全标记或其他校验合并

## Output Contract

- 比例校验通过并保留分摊对象，或返回 HARD_FAIL 及固定错误信息“Split payment proportions must sum to 1.0”。

## Example Therapist Responses

### Example 1

- Client/Input: 分摊对象比例之和为 1.0005
- Therapist/Output: 校验通过，分摊对象保留入库
- Notes: 在 ±0.001 容差内

### Example 2

- Client/Input: 分摊对象比例之和为 0.98
- Therapist/Output: HARD_FAIL: Split payment proportions must sum to 1.0
- Notes: 超出容差

## Triggers

- 付款字段为包含多币种的分摊对象
- 需要判断多币种分摊比例是否有效

## Examples

### Example 1

Input:

  分摊对象比例之和为 1.0005

Output:

  校验通过，分摊对象保留入库

Notes:

  在 ±0.001 容差内

### Example 2

Input:

  分摊对象比例之和为 0.98

Output:

  HARD_FAIL: Split payment proportions must sum to 1.0

Notes:

  超出容差
