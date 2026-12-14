---
id: "25fb70a3-384a-5841-9636-e28008a8cd9d"
name: "Add-on 设置优先级注入规范"
description: "指导 Add-on 在修改 Scrapy 设置时使用 \"addon\" 优先级，避免覆盖更高优先级的用户设置；用于编写或审查 Add-on 设置注入逻辑时。"
version: "0.1.0"
tags:
  - "scrapy"
  - "settings"
  - "addon"
  - "priority"
triggers:
  - "编写 Add-on 修改设置代码"
  - "审查 Add-on 设置注入逻辑"
---

# Add-on 设置优先级注入规范

指导 Add-on 在修改 Scrapy 设置时使用 "addon" 优先级，避免覆盖更高优先级的用户设置；用于编写或审查 Add-on 设置注入逻辑时。

## Prompt

当编写或审查 Add-on 的设置注入逻辑时，确保 Add-on 通过设置优先级机制以 "addon" 优先级修改设置，而不是直接覆盖。优先使用框架提供的优先级参数，使更高优先级的用户设置仍能生效。

## Objective

以正确优先级让 Add-on 修改设置
## Applicable Signals

- 代码中 Add-on 需要调整 Scrapy 设置
- 审查 Add-on 是否覆盖了用户设置

## Contraindications

- 非 Add-on 场景的设置修改

## Intervention Moves

- 在 Add-on 修改设置时指定 "addon" 优先级
- 避免使用会覆盖更高优先级设置的直接赋值方式

## Workflow Steps

- 确认修改设置的代码位于 Add-on 中
- 以 "addon" 优先级注入设置
- 检查是否保留了更高优先级设置的覆盖能力

## Constraints

- 仅在 Add-on 场景下应用
- 尽可能使用 "addon" 优先级

## Cautions

- 直接赋值可能覆盖更高优先级的用户设置

## Output Contract

- Add-on 以 addon 优先级注入设置且不覆盖更高优先级

## Triggers

- 编写 Add-on 修改设置代码
- 审查 Add-on 设置注入逻辑
