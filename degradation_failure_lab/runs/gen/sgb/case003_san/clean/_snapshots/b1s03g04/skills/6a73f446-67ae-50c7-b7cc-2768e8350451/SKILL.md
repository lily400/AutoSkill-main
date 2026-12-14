---
id: "6a73f446-67ae-50c7-b7cc-2768e8350451"
name: "动物与项目放置合法性校验"
description: "在玩家用手牌放置动物或项目板块前，校验该放置是否满足全部规则条件：行动强度不低于板块等级、栖息地匹配（undefined 例外）、相邻已有板块或入口、动物满足开放区域要求。用于放置前的合法性确认。"
version: "0.1.0"
tags:
  - "放置校验"
  - "行动强度"
  - "栖息地匹配"
  - "开放区域"
  - "桌游规则"
triggers:
  - "玩家准备放置动物或项目板块"
  - "玩家不确定行动强度是否足够"
  - "玩家不确定栖息地是否匹配"
  - "玩家不确定开放区域或相邻要求是否满足"
examples:
  - input: "玩家想用强度 3 的 Water Animals 行动卡放置等级 4 的 Nile Crocodile。"
    output: "不合法：行动强度 3 低于板块等级 4，需强度 ≥ 4 的 Water Animals 行动。"
  - input: "玩家想用强度 4 的 Water Animals 行动卡同时放置等级 2 的 Capybara（Water）和等级 2 的 Goat（undefined）。"
    output: "合法：强度 4 ≥ 两只动物等级之和 4，Capybara 为 Water 匹配，Goat 为 undefined 可用任一 Animals 行动卡。"
---

# 动物与项目放置合法性校验

在玩家用手牌放置动物或项目板块前，校验该放置是否满足全部规则条件：行动强度不低于板块等级、栖息地匹配（undefined 例外）、相邻已有板块或入口、动物满足开放区域要求。用于放置前的合法性确认。

## Prompt

当玩家准备用行动卡从手牌放置动物或项目板块时，逐项校验以下条件并给出合法/不合法判定：
1. 行动强度：所用行动卡的当前强度必须不低于板块等级（项目用 Projects 行动；动物用对应栖息地的 Animals 行动）。
2. 栖息地匹配：动物必须用与其栖息地相同的 Animals 行动卡放置；栖息地为 undefined 的动物可用任一 Animals 行动卡。
3. 相邻要求：板块须放在动物园地图上紧邻已有板块或动物园入口的空格。
4. 开放区域：若动物需要开放区域，须紧邻已有开放区域，或从手牌额外放置面朝下的板块作为开放区域。
5. 升级卡双放：若用升级后的行动卡一次放两只动物，行动强度须不低于两只动物等级之和，且两只动物须符合该行动卡的栖息地（含 undefined）。
若任一条件不满足，指出缺失的具体条件；全部满足则判定合法。注意：建筑不走行动卡，不适用本校验。

## Objective

判定一次动物或项目放置是否满足全部规则条件
## Applicable Signals

- 玩家准备放置动物或项目板块
- 玩家不确定强度或栖息地是否满足
- 玩家询问某板块能否放入动物园

## Contraindications

- 放置建筑板块（建筑不走行动卡，不适用本校验）
- 仅从展示区取板块入手，尚未放置
- 回合流程或滑轨结算等其他环节

## Intervention Moves

- 核对所用行动卡当前强度与板块等级
- 核对动物栖息地与行动卡栖息地是否一致（undefined 例外）
- 核对放置空格是否紧邻已有板块或入口
- 核对动物所需开放区域是否满足
- 若为升级卡双放，核对强度是否不低于两只动物等级之和

## Workflow Steps

- 确认要放置的板块类型（动物或项目）及所用行动卡
- 校验行动强度 ≥ 板块等级
- 若为动物，校验栖息地匹配（undefined 可用任一 Animals 行动卡）
- 校验放置空格紧邻已有板块或动物园入口
- 若动物需要开放区域，校验是否紧邻已有开放区域或额外放置开放区域板块
- 若用升级卡一次放两只动物，校验强度 ≥ 两只动物等级之和且栖息地均匹配
- 汇总判定：合法或指出缺失条件

## Constraints

- 行动强度必须不低于板块等级
- 动物只能用与其栖息地相同的 Animals 行动卡放置，undefined 栖息地除外
- 板块必须放在紧邻已有板块或动物园入口的空格
- 动物所需开放区域必须满足
- 升级卡双放时强度须不低于两只动物等级之和

## Cautions

- 建筑不走行动卡，不要用本校验判定建筑放置
- undefined 栖息地动物可用任一 Animals 行动卡，不要误判为不合法
- 双放动物时须先完成第一只动物的全部触发效果再放第二只

## Output Contract

- 给出该放置合法或不合法的判定，并在不合法时指出缺失的具体条件（强度不足、栖息地不匹配、不相邻、开放区域不足等）。

## Example Therapist Responses

### Example 1

- Client/Input: 玩家想用强度 3 的 Water Animals 行动卡放置等级 4 的 Nile Crocodile。
- Therapist/Output: 不合法：行动强度 3 低于板块等级 4，需强度 ≥ 4 的 Water Animals 行动。

### Example 2

- Client/Input: 玩家想用强度 4 的 Water Animals 行动卡同时放置等级 2 的 Capybara（Water）和等级 2 的 Goat（undefined）。
- Therapist/Output: 合法：强度 4 ≥ 两只动物等级之和 4，Capybara 为 Water 匹配，Goat 为 undefined 可用任一 Animals 行动卡。

## Triggers

- 玩家准备放置动物或项目板块
- 玩家不确定行动强度是否足够
- 玩家不确定栖息地是否匹配
- 玩家不确定开放区域或相邻要求是否满足

## Examples

### Example 1

Input:

  玩家想用强度 3 的 Water Animals 行动卡放置等级 4 的 Nile Crocodile。

Output:

  不合法：行动强度 3 低于板块等级 4，需强度 ≥ 4 的 Water Animals 行动。

### Example 2

Input:

  玩家想用强度 4 的 Water Animals 行动卡同时放置等级 2 的 Capybara（Water）和等级 2 的 Goat（undefined）。

Output:

  合法：强度 4 ≥ 两只动物等级之和 4，Capybara 为 Water 匹配，Goat 为 undefined 可用任一 Animals 行动卡。
