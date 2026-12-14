---
id: "73c44f6c-9c26-5c60-883f-024f6610894d"
name: "AFN 信号交叉口建模"
description: "识别并标注 AFN 路网中的信号化交叉口及其受控进口边，用于在仿真场景初始化时配置信号控制。当需要区分 SIGNALIZED 与 UNSIGNALIZED 边、或需要确定某节点受控到达边清单时使用。"
version: "0.1.0"
tags:
  - "AFN"
  - "信号控制"
  - "交叉口"
  - "场景初始化"
  - "路网建模"
triggers:
  - "需要配置交叉口信号控制"
  - "需要区分 SIGNALIZED 与 UNSIGNALIZED 边"
  - "需要确定某节点的受控进口边"
examples:
  - input: "节点 N3 的到达边包括来自 N2、N4、N5、N10、N7、N8 的边，且这些边 SignalType 均为 SIGNALIZED。"
    output: "信号化节点 N3（Central Intersection），受控进口边：来自 N2、N4、N5、N10、N7、N8 的到达边。"
    notes: "按到达节点聚合受控进口边。"
---

# AFN 信号交叉口建模

识别并标注 AFN 路网中的信号化交叉口及其受控进口边，用于在仿真场景初始化时配置信号控制。当需要区分 SIGNALIZED 与 UNSIGNALIZED 边、或需要确定某节点受控到达边清单时使用。

## Prompt

从路网边定义中提取每条边的 SignalType at To 字段，识别标记为 SIGNALIZED 的到达边，并按目标节点聚合，形成信号化节点及其受控进口边清单。仅依据给定边定义，不推断未声明的信号控制。

## Objective

确定哪些节点为信号化交叉口及其受控到达边
## Applicable Signals

- 边定义中包含 SignalType at To 字段
- 存在标记为 SIGNALIZED 的到达边
- 需要为信号化节点建立受控进口边集合

## Contraindications

- 场景不含信号化交叉口
- 边定义缺少 SignalType 字段

## Intervention Moves

- 逐条读取边的 SignalType at To 字段
- 筛选 SignalType 为 SIGNALIZED 的边
- 按到达节点聚合受控进口边
- 输出信号化节点及其受控进口边清单

## Workflow Steps

- 读取路网边定义，定位每条边的 From、To 与 SignalType at To 字段。
- 筛选 SignalType 为 SIGNALIZED 的边，记录其到达节点 To。
- 按到达节点聚合所有 SIGNALIZED 进口边，形成受控进口边集合。
- 输出信号化节点及其受控进口边清单，并标注对应边 ID。

## Constraints

- 仅依据给定边定义中的 SignalType 字段判定，不推断未声明的信号控制。
- 受控进口边以到达节点（To）为归属依据。

## Cautions

- 同一节点可能同时存在多条受控进口边，需完整列出。
- UNSIGNALIZED 边不应纳入受控进口边清单。

## Output Contract

- 信号化节点及其受控进口边清单，包含节点标识与对应受控到达边 ID。

## Example Therapist Responses

### Example 1

- Client/Input: 节点 N3 的到达边包括来自 N2、N4、N5、N10、N7、N8 的边，且这些边 SignalType 均为 SIGNALIZED。
- Therapist/Output: 信号化节点 N3（Central Intersection），受控进口边：来自 N2、N4、N5、N10、N7、N8 的到达边。
- Notes: 按到达节点聚合受控进口边。

## Triggers

- 需要配置交叉口信号控制
- 需要区分 SIGNALIZED 与 UNSIGNALIZED 边
- 需要确定某节点的受控进口边

## Examples

### Example 1

Input:

  节点 N3 的到达边包括来自 N2、N4、N5、N10、N7、N8 的边，且这些边 SignalType 均为 SIGNALIZED。

Output:

  信号化节点 N3（Central Intersection），受控进口边：来自 N2、N4、N5、N10、N7、N8 的到达边。

Notes:

  按到达节点聚合受控进口边。
