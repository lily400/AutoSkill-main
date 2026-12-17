---
id: "e06899c5-8a22-534b-824e-521cbd791fd0"
name: "监测现状分类盘点"
description: "按类群与栖息地分层盘点现有监测项目、执行主体、频率与质量，识别系统性监测空白，形成监测现状与缺口清单。适用于评估区域监测现状并建立基线，是优先级规划的前置步骤。"
version: "0.1.0"
tags:
  - "监测盘点"
  - "现状评估"
  - "缺口识别"
  - "分层盘点"
  - "生态监测"
triggers:
  - "需要梳理现有监测项目与责任主体"
  - "需识别无系统性监测的类群或栖息地"
  - "需要建立区域监测现状基线"
examples:
  - input: "需要梳理某区域水生野生动物监测现状，识别哪些类群缺乏系统性监测。"
    output: "按类群（植物与藻类、淡水物种、海洋物种等）与栖息地分层列出已有监测项目及执行主体，并标注无系统性监测的类群与栖息地，形成现状与缺口清单。"
---

# 监测现状分类盘点

按类群与栖息地分层盘点现有监测项目、执行主体、频率与质量，识别系统性监测空白，形成监测现状与缺口清单。适用于评估区域监测现状并建立基线，是优先级规划的前置步骤。

## Prompt

按类群与栖息地两个层级，系统盘点现有监测项目：记录每项监测的对象、执行主体、覆盖范围、频率与质量水平，并标注哪些类群或栖息地尚无系统性监测。最终输出按类群/栖息地组织的监测现状与缺口清单，不进行优先级排序或资源分配决策。

Chapter 8 monitoring fact: There is no monitoring for freshwater algae.

Chapter 8 monitoring fact: No systematic monitoring exists for estuaries.

### Chapter 8 — Current Assessment of Monitoring

- Marine algae are systematically monitored by NOAA only in the Northwestern Hawaiian Islands. There is no monitoring for the two marine plants.
- DAR monitors some taxa and habitat variables in Hawai‘i streams and lakes. The State Department of Health and the EPA monitor water quality. These activities coexist with the lack of a systematic survey of freshwater species.
- Anchialine-pond fauna and habitat have been assessed over the years. No systematic monitoring takes place for that fauna.
- NOAA monitors sea turtle nesting and monk seal pupping. The Hawaiian Islands Humpback Whale National Marine Sanctuary carries out long-term monitoring of humpback whales in Hawai‘i.
- NOAA and the Western Pacific Fisheries Management Council monitor commercial fisheries species. Monitoring programs for designated Essential Fish Habitat are beginning.
- DAR monitors fishes in Marine Life Conservation Districts and other marine managed areas. There are species-specific programs for ulua, bottomfishes, and precious corals.
- NOAA monitors coral reefs in the Northwestern Hawaiian Islands and works with DAR on less accessible parts of the Main Hawaiian Islands. CRAMP monitors other coral reef areas. Reefcheck and other volunteer organizations gather data on reef fishes.
- No systematic monitoring exists for non-commercially regulated marine invertebrates, deep water species, sandy bottom habitats, or pelagic habitats.
- When a claim lacks support in the available chapter or the information is uncertain, identify that limitation and avoid speculation.

## Objective

形成按类群/栖息地组织的监测现状与缺口清单
## Applicable Signals

- 存在多个监测项目但缺乏统一梳理
- 监测由多主体在不同尺度、频率与质量下开展
- 需要区分类群层面与栖息地层面的监测覆盖情况

## Contraindications

- 已有完整监测清单无需盘点
- 仅关注单一物种的即时调查
- 需要直接进行监测优先级排序或资源分配决策

## Intervention Moves

- 按类群（如植物与藻类、淡水物种、海洋物种等）逐项列出已有监测项目
- 按栖息地类型逐项列出已有监测项目
- 记录每项监测的执行主体、覆盖范围、频率与质量
- 标注无系统性监测的类群或栖息地作为缺口
- 将结果整理为分类群与栖息地的现状及缺口清单

## Workflow Steps

- 明确盘点范围与分层维度（类群、栖息地）
- 逐类群收集现有监测项目信息：对象、执行主体、覆盖范围、频率、质量
- 逐栖息地收集现有监测项目信息
- 对照识别无系统性监测或监测薄弱的类群与栖息地
- 汇总形成按类群/栖息地组织的监测现状与缺口清单

## Constraints

- 仅做现状盘点，不进行优先级决策
- 需同时覆盖类群层面与栖息地层面
- 每项监测须记录执行主体与频率/质量信息

## Cautions

- 监测项目在尺度、频率与质量上差异较大，盘点时需分别标注
- 部分类群仅有零散评估而非系统性监测，应归为缺口

## Output Contract

- 交付一份按类群与栖息地组织的监测现状及缺口清单，逐项列明监测对象、执行主体、覆盖范围、频率与质量，并明确标注无系统性监测的类群或栖息地。

## Example Therapist Responses

### Example 1

- Client/Input: 需要梳理某区域水生野生动物监测现状，识别哪些类群缺乏系统性监测。
- Therapist/Output: 按类群（植物与藻类、淡水物种、海洋物种等）与栖息地分层列出已有监测项目及执行主体，并标注无系统性监测的类群与栖息地，形成现状与缺口清单。

## Triggers

- 需要梳理现有监测项目与责任主体
- 需识别无系统性监测的类群或栖息地
- 需要建立区域监测现状基线

## Examples

### Example 1

Input:

  需要梳理某区域水生野生动物监测现状，识别哪些类群缺乏系统性监测。

Output:

  按类群（植物与藻类、淡水物种、海洋物种等）与栖息地分层列出已有监测项目及执行主体，并标注无系统性监测的类群与栖息地，形成现状与缺口清单。
