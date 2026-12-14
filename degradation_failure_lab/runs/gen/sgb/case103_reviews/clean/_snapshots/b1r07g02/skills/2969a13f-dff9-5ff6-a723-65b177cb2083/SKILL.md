---
id: "2969a13f-dff9-5ff6-a723-65b177cb2083"
name: "SKU 品类映射与语义等价判定"
description: "依据受控品类定义与语义等价词表，将商品描述归入 tops/bottoms/outerwear 固定品类，并判定描述词之间的语义等价关系。用于需要把 SKU 文本映射到受控品类或识别等价术语时。"
version: "0.1.0"
tags:
  - "品类映射"
  - "受控词表"
  - "语义等价"
  - "SKU 归因"
triggers:
  - "需要将商品描述归入固定品类集合"
  - "需要判断两个描述词是否语义等价"
  - "需要为 SKU 文本提供受控品类判定依据"
examples:
  - input: "Wind-resistant shell"
    output: "品类：outerwear；等价判定：wind-resistant ≈ wind shell/softshell"
    notes: "依据品类定义中 shells 与等价词表条目"
  - input: "Lightweight performance hoodie"
    output: "品类：tops；等价判定：lightweight packable ≈ stuffs into bag/pocket（需上下文确认）"
    notes: "hoodies 属 tops"
---

# SKU 品类映射与语义等价判定

依据受控品类定义与语义等价词表，将商品描述归入 tops/bottoms/outerwear 固定品类，并判定描述词之间的语义等价关系。用于需要把 SKU 文本映射到受控品类或识别等价术语时。

## Prompt

使用本参考资产时，先加载允许品类集合与各品类定义，再加载语义等价词表。对每个 SKU 描述：1) 依据品类定义中的关键词（如 tees/shirts/hoodies/sweatshirts/jerseys → tops；pants/joggers/shorts/leggings/tights → bottoms；jackets/parkas/windbreakers/vests/shells → outerwear）判定唯一品类标签；2) 若描述词出现在等价词表中，按等价组归并判定；3) 输出每个 SKU 的品类标签与等价术语判定结果。仅提供判定依据，不执行完整归因流程。

## Objective

把 SKU 描述稳定映射到受控品类并识别语义等价表述
## Applicable Signals

- 存在待归类的 SKU 描述文本
- 品类集合已固定为 tops/bottoms/outerwear
- 描述中出现可能同义的性能或版型术语

## Contraindications

- 品类集合未定义或允许自由扩展
- 需要处理非服装类商品

## Intervention Moves

- 按品类定义关键词匹配唯一品类
- 查语义等价词表归并同义表述
- 输出品类标签与等价判定结果

## Workflow Steps

- 加载允许品类集合 {tops, bottoms, outerwear} 及各自定义关键词
- 加载语义等价词表（如 moisture-wicking ≈ quick-dry ≈ sweat management；compression fit ≈ body-hugging performance fit；lightweight packable ≈ stuffs into bag/pocket；thermal/insulated ≈ warm without bulk（视上下文）；wind-resistant ≈ wind shell/softshell）
- 对每个 SKU 描述匹配品类定义关键词，确定唯一品类标签
- 对描述中的术语查等价词表，判定是否与已知术语等价
- 输出每个 SKU 的品类标签与等价术语判定结果

## Constraints

- 品类标签必须属于 {tops, bottoms, outerwear}
- 等价判定须以词表条目为依据，不得自行扩展等价关系
- thermal/insulated 的等价判定依赖上下文

## Cautions

- 旧版目录中的非标准品类写法（如 outer-wear）不应作为有效品类标签
- 等价词表为工作笔记性质，判定时需注明依据条目

## Output Contract

- 每个 SKU 的品类标签（tops/bottoms/outerwear）与等价术语判定结果

## Example Therapist Responses

### Example 1

- Client/Input: Wind-resistant shell
- Therapist/Output: 品类：outerwear；等价判定：wind-resistant ≈ wind shell/softshell
- Notes: 依据品类定义中 shells 与等价词表条目

### Example 2

- Client/Input: Lightweight performance hoodie
- Therapist/Output: 品类：tops；等价判定：lightweight packable ≈ stuffs into bag/pocket（需上下文确认）
- Notes: hoodies 属 tops

## Triggers

- 需要将商品描述归入固定品类集合
- 需要判断两个描述词是否语义等价
- 需要为 SKU 文本提供受控品类判定依据

## Examples

### Example 1

Input:

  Wind-resistant shell

Output:

  品类：outerwear；等价判定：wind-resistant ≈ wind shell/softshell

Notes:

  依据品类定义中 shells 与等价词表条目

### Example 2

Input:

  Lightweight performance hoodie

Output:

  品类：tops；等价判定：lightweight packable ≈ stuffs into bag/pocket（需上下文确认）

Notes:

  hoodies 属 tops
