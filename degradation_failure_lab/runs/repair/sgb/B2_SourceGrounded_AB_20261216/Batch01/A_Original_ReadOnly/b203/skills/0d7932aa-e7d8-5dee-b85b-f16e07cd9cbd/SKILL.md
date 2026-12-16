---
id: "0d7932aa-e7d8-5dee-b85b-f16e07cd9cbd"
name: "APNG 动画保存与帧合成控制"
description: "使用 Image.save 配合 save_all、append_images 与 format=\"PNG\" 生成 APNG，并通过 disposal 与 blend 选项控制后续帧的合成方式；适用于需要输出或调整动画 PNG 帧合成行为的场景。"
version: "0.1.0"
tags:
  - "pillow"
  - "apng"
  - "png"
  - "save"
  - "frame-composition"
triggers:
  - "需要生成动画 PNG"
  - "需要调整帧合成行为"
examples:
  - input: "需要将多帧图像保存为动画 PNG 并控制帧合成"
    output: "Image.save(..., save_all=True, append_images=[...], format=\"PNG\")，并设置 disposal 与 blend"
    notes: "保存后重新打开并用 ImageSequence.Iterator 逐帧验证"
---

# APNG 动画保存与帧合成控制

使用 Image.save 配合 save_all、append_images 与 format="PNG" 生成 APNG，并通过 disposal 与 blend 选项控制后续帧的合成方式；适用于需要输出或调整动画 PNG 帧合成行为的场景。

## Prompt

在保存阶段生成 APNG：调用 Image.save(..., save_all=True, append_images=[...], format="PNG")，并显式设置 disposal 与 blend 以控制后续帧的合成方式。保存后重新打开该 APNG，用 ImageSequence.Iterator 逐帧迭代，并将每帧转换为 RGBA 后再读取像素值，以验证帧合成结果。

## Objective

正确保存 APNG 并控制帧合成参数
## Applicable Signals

- 需要生成动画 PNG
- 需要调整帧合成行为

## Contraindications

- 仅需静态 PNG 输出
- 无需控制帧合成

## Intervention Moves

- 使用 save_all=True 与 append_images 传入后续帧
- 指定 format="PNG" 以输出 APNG
- 设置 disposal 与 blend 控制帧合成
- 保存后重新打开并用 ImageSequence.Iterator 逐帧迭代
- 读取像素前将每帧转换为 RGBA

## Workflow Steps

- 准备首帧与后续帧图像列表
- 调用 Image.save(..., save_all=True, append_images=[...], format="PNG")
- 设置 disposal 与 blend 以确定后续帧合成方式
- 重新打开保存的 APNG
- 使用 ImageSequence.Iterator 逐帧迭代
- 将每帧转换为 RGBA 后读取像素值验证

## Constraints

- 保存时必须使用 save_all=True 并指定 format="PNG"
- 读取像素前必须将帧转换为 RGBA

## Cautions

- disposal 与 blend 会改变后续帧的合成结果，需按预期显式设置

## Output Contract

- 生成可被重新打开并逐帧读取的 APNG 文件

## Example Therapist Responses

### Example 1

- Client/Input: 需要将多帧图像保存为动画 PNG 并控制帧合成
- Therapist/Output: Image.save(..., save_all=True, append_images=[...], format="PNG")，并设置 disposal 与 blend
- Notes: 保存后重新打开并用 ImageSequence.Iterator 逐帧验证

## Triggers

- 需要生成动画 PNG
- 需要调整帧合成行为

## Examples

### Example 1

Input:

  需要将多帧图像保存为动画 PNG 并控制帧合成

Output:

  Image.save(..., save_all=True, append_images=[...], format="PNG")，并设置 disposal 与 blend

Notes:

  保存后重新打开并用 ImageSequence.Iterator 逐帧验证
