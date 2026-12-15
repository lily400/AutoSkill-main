---
id: "a8074149-79ef-5f03-95e1-0c890ccb70d0"
name: "墙分类与主墙判定"
description: "依据墙地图将各墙归类为主墙或非主墙，为后续排程提供分类基础。适用于需要先明确墙属性的判定步骤。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "分类判定"
  - "规则查表"
triggers:
  - "需要判定某墙是否为主墙"
  - "排程前需建立墙分类清单"
examples:
  - input: "墙地图：Wall 1 Main、Wall 2 Main、Wall 3 Main、Wall 4 Main、Wall 5 Boulder of the Week"
    output: "主墙：Wall 1、Wall 2、Wall 3、Wall 4；非主墙：Wall 5（Boulder of the Week，不属主墙）"
    notes: "分类仅依据墙地图标注"
---

# 墙分类与主墙判定

依据墙地图将各墙归类为主墙或非主墙，为后续排程提供分类基础。适用于需要先明确墙属性的判定步骤。

## Prompt

读取墙地图与分类说明，逐面墙判定其属性：标注为 Main 的墙归为主墙，标注为 Boulder of the Week 等非 Main 类别的墙归为非主墙。输出每面墙的分类结果，并明确说明非主墙不计入主墙集合。仅做分类判定，不进行排程或安全判断。

## Objective

正确区分主墙与非主墙
## Applicable Signals

- 提供了墙地图及墙类别标注
- 后续步骤需要主墙集合作为输入

## Contraindications

- 墙地图缺失或分类定义不明时不应执行

## Intervention Moves

- 逐面读取墙地图中的墙编号与类别标注
- 将标注为 Main 的墙归入主墙集合
- 将 Boulder of the Week 等非 Main 类别归为非主墙
- 输出完整分类清单并注明非主墙不属主墙

## Workflow Steps

- 获取墙地图与分类说明
- 逐面墙读取其类别标注
- 按标注判定主墙或非主墙
- 汇总输出每面墙的分类结果

## Constraints

- 分类仅依据墙地图标注，不依据人员日程或聊天信息
- 非主墙不得计入主墙集合

## Cautions

- 若墙地图未覆盖某墙或标注含糊，应标记为待确认而非自行推断

## Output Contract

- 每面墙的主墙/非主墙分类结果清单，并明确非主墙不计入主墙集合。

## Example Therapist Responses

### Example 1

- Client/Input: 墙地图：Wall 1 Main、Wall 2 Main、Wall 3 Main、Wall 4 Main、Wall 5 Boulder of the Week
- Therapist/Output: 主墙：Wall 1、Wall 2、Wall 3、Wall 4；非主墙：Wall 5（Boulder of the Week，不属主墙）
- Notes: 分类仅依据墙地图标注

## Triggers

- 需要判定某墙是否为主墙
- 排程前需建立墙分类清单

## Examples

### Example 1

Input:

  墙地图：Wall 1 Main、Wall 2 Main、Wall 3 Main、Wall 4 Main、Wall 5 Boulder of the Week

Output:

  主墙：Wall 1、Wall 2、Wall 3、Wall 4；非主墙：Wall 5（Boulder of the Week，不属主墙）

Notes:

  分类仅依据墙地图标注
