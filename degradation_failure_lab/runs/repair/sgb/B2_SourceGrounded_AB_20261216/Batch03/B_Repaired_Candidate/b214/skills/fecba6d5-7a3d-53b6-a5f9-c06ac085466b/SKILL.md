---
id: "fecba6d5-7a3d-53b6-a5f9-c06ac085466b"
name: "微状态 API 名称索引：dynamic、static 与 plot"
description: "仅根据冻结源文档登记NeuroKit2 M/EEG microstates模块中的函数名称；源文未提供签名、参数、算法、返回值或调用顺序，必须在使用前查阅对应版本的官方API文档，不得根据函数名推断行为。"
version: "0.1.0"
tags:
  - "NeuroKit2"
  - "M/EEG"
  - "microstates"
  - "API索引"
triggers:
  - "需要定位源文列出的microstates API名称"
  - "需要核对函数是否出现在冻结的microstates.md中"
examples:
  - input: "microstates.md中列出了microstates_dynamic, microstates_static, microstates_plot。"
    output: "确认这些函数名称出现在源文清单中；函数签名、功能细节、参数、返回值和推荐调用顺序均未由该源文说明，需查阅对应版本官方文档。"
    notes: "名称存在不等于功能语义已得到源文验证。"
---

# 微状态 API 名称索引：dynamic、static 与 plot

本技能是函数名称索引与证据边界提醒，不是函数使用教程。冻结源文 `microstates.md` 仅列出函数名称及模块路径，没有给出函数签名、参数、算法、输出结构、版本兼容性或推荐流水线。

## Prompt

当任务涉及以下源文列出的API时，确认其名称与模块路径，并明确说明当前源文仅支持“该函数名称存在”这一事实。不得根据函数名推断预处理、峰值定义、分段算法、最优类别数、分类标签、统计指标或绘图结果。实际调用前必须查阅与安装版本一致的官方API文档/函数文档；若不可用，标记UNKNOWN并停止给出参数或代码建议。

## Objective

准确定位源文列出的microstates函数名称，同时防止把名称索引误当成功能说明。

## Source-Supported API Names

- `microstates_dynamic`
- `microstates_static`
- `microstates_plot`

模块路径均为 `neurokit2.microstates.<function_name>`。

## Applicable Signals

- 需要确认上述函数名称是否出现在冻结源文档中
- 需要整理NeuroKit2 M/EEG microstates API清单
- 需要明确源文对API行为的证据边界

## Contraindications

- 需要仅凭本源文给出函数参数、算法、输出结构或运行代码
- 需要断言函数调用顺序或前后置条件
- 需要推断函数名所暗示的功能而没有对应版本文档

## Intervention Moves

- 核对函数名是否出现在冻结源文`microstates.md`
- 记录模块路径
- 将未提供的签名、参数、功能、返回值和调用顺序标记UNKNOWN
- 提示查阅与当前安装版本一致的官方API文档

## Workflow Steps

- 确认任务涉及的函数名
- 在源文清单中核对名称及模块路径
- 明确列出源文未说明的内容：签名、参数、算法、返回值、版本和调用顺序
- 不生成未经官方文档支持的调用示例或流水线

## Constraints

- 只把函数名称与模块路径视为源文已支持事实
- 不得将`microstates_dynamic, microstates_static, microstates_plot`描述为已验证的预处理/分析/可视化功能
- 不得推断函数输出或调用顺序
- 不得把microstates模块的API推断推广到EEG或Markov模块

## Cautions

- 函数名具有提示性，但名称本身不足以证明实际行为
- 官方API可能随版本变化；查阅文档时必须匹配当前安装版本
- 若官方文档不可访问，保留UNKNOWN，不猜测

## Output Contract

- 函数名称与模块路径核对结果，以及签名/参数/算法/输出/调用顺序的UNKNOWN清单；不得只凭本源文生成可执行调用代码。

## Example Therapist Responses

### Example 1

- Client/Input: 请解释 `microstates_dynamic, microstates_static, microstates_plot` 的参数和返回值。
- Therapist/Output: 冻结源文仅列出这些函数名称和模块路径，没有提供参数或返回值。需查阅对应安装版本的官方API文档；在取得文档前将这些字段标记UNKNOWN。
- Notes: 不根据函数名称补造API细节。

## Triggers

- 需要定位源文列出的microstates API名称
- 需要核对函数是否出现在冻结的microstates.md中

## Examples

### Example 1

Input:

  请解释 `microstates_dynamic, microstates_static, microstates_plot` 的参数和返回值。

Output:

  冻结源文仅列出这些函数名称和模块路径，没有提供参数或返回值。需查阅对应安装版本的官方API文档；在取得文档前将这些字段标记UNKNOWN。

Notes:

  不根据函数名称补造API细节。
