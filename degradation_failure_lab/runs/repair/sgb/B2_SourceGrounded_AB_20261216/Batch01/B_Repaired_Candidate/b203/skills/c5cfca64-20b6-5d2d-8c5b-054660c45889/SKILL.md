---
id: "c5cfca64-20b6-5d2d-8c5b-054660c45889"
name: "APNG 帧遍历与 RGBA 像素读取"
description: "重新打开已保存的 APNG，用 ImageSequence.Iterator 逐帧遍历，并在读取像素值前将每帧转换为 RGBA，用于逐帧检查或提取动画帧像素数据。"
version: "0.1.0"
tags:
  - "pillow"
  - "apng"
  - "ImageSequence"
  - "RGBA"
  - "帧遍历"
triggers:
  - "需要逐帧检查 APNG"
  - "需要读取帧像素值"
---

# APNG 帧遍历与 RGBA 像素读取

重新打开已保存的 APNG，用 ImageSequence.Iterator 逐帧遍历，并在读取像素值前将每帧转换为 RGBA，用于逐帧检查或提取动画帧像素数据。

## Prompt

打开目标 APNG 文件，使用 ImageSequence.Iterator 按顺序遍历帧；对每一帧先转换为 RGBA 模式，再读取像素值。保持帧顺序，逐帧处理，不要跳过模式转换步骤。

## Objective

逐帧读取 APNG 像素数据
## Applicable Signals

- 已有保存完成的 APNG 文件需要校验
- 需要访问动画帧的像素级数据

## Contraindications

- 仅需保存动画
- 无需像素级访问

## Intervention Moves

- 重新打开已保存的 APNG
- 使用 ImageSequence.Iterator 按顺序遍历帧
- 将每帧转换为 RGBA 后再读取像素值

## Workflow Steps

- 打开目标 APNG 文件
- 通过 ImageSequence.Iterator 逐帧遍历
- 对每帧执行 RGBA 模式转换
- 读取转换后帧的像素值

## Constraints

- 读取像素前必须先转换为 RGBA
- 保持帧的原始顺序

## Cautions

- 未转换模式直接读取像素可能得到非预期结果

## Output Contract

- 按顺序获得可读取像素的 RGBA 帧序列

## Triggers

- 需要逐帧检查 APNG
- 需要读取帧像素值
