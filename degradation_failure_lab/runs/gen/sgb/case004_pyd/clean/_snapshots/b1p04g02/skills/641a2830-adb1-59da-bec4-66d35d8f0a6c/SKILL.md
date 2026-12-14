---
id: "641a2830-adb1-59da-bec4-66d35d8f0a6c"
name: "TypeAdapter 与 mypy 类型标注兼容"
description: "当 mypy 对 TypeAdapter 实例化报错时，通过显式变量类型标注（如 TypeAdapter[Union[str, int]]）并配合 type: ignore 规避，使代码通过静态类型检查。适用于静态类型检查与 TypeAdapter 构造冲突的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "mypy"
  - "静态类型"
  - "类型标注"
triggers:
  - "mypy 在实例化 TypeAdapter 时抛出错误"
  - "静态类型检查与 TypeAdapter 构造冲突"
examples:
  - input: "from typing import Union\nfrom pydantic import TypeAdapter\nta = TypeAdapter(Union[str, int])"
    output: "ta: TypeAdapter[Union[str, int]] = TypeAdapter(Union[str, int])  # type: ignore[arg-type]"
    notes: "显式标注变量类型并抑制构造处的 arg-type 报错"
---

# TypeAdapter 与 mypy 类型标注兼容

当 mypy 对 TypeAdapter 实例化报错时，通过显式变量类型标注（如 TypeAdapter[Union[str, int]]）并配合 type: ignore 规避，使代码通过静态类型检查。适用于静态类型检查与 TypeAdapter 构造冲突的场景。

## Prompt

当 mypy 在实例化 TypeAdapter 时抛出类型错误，为变量添加显式类型标注（如 ta: TypeAdapter[Union[str, int]] = TypeAdapter(Union[str, int])），并在构造调用处添加 # type: ignore[arg-type] 注释以抑制该报错，随后重新运行 mypy 确认通过。

## Objective

解决 mypy 对 TypeAdapter 实例化的类型报错
## Applicable Signals

- mypy 对 TypeAdapter(...) 调用报 arg-type 错误
- 项目使用 mypy 进行静态类型检查

## Contraindications

- 未使用 mypy 或静态类型检查
- 运行时验证/序列化问题而非类型检查问题

## Intervention Moves

- 为 TypeAdapter 变量添加显式泛型类型标注
- 在构造调用处添加 # type: ignore[arg-type] 注释

## Workflow Steps

- 确认 mypy 报错发生在 TypeAdapter 实例化处
- 为变量添加显式类型标注，如 ta: TypeAdapter[Union[str, int]]
- 在 TypeAdapter(...) 调用行添加 # type: ignore[arg-type]
- 重新运行 mypy 确认检查通过

## Constraints

- 仅在静态类型检查层面处理，不改变运行时行为
- type: ignore 应尽量限定到具体错误码

## Cautions

- TypeAdapter 实例不是类型，不能用作字段的类型注解
- 过度使用 type: ignore 可能掩盖其他真实类型错误

## Output Contract

- 带显式标注的 TypeAdapter 变量通过 mypy 检查

## Example Therapist Responses

### Example 1

- Client/Input: from typing import Union
from pydantic import TypeAdapter
ta = TypeAdapter(Union[str, int])
- Therapist/Output: ta: TypeAdapter[Union[str, int]] = TypeAdapter(Union[str, int])  # type: ignore[arg-type]
- Notes: 显式标注变量类型并抑制构造处的 arg-type 报错

## Triggers

- mypy 在实例化 TypeAdapter 时抛出错误
- 静态类型检查与 TypeAdapter 构造冲突

## Examples

### Example 1

Input:

  from typing import Union
  from pydantic import TypeAdapter
  ta = TypeAdapter(Union[str, int])

Output:

  ta: TypeAdapter[Union[str, int]] = TypeAdapter(Union[str, int])  # type: ignore[arg-type]

Notes:

  显式标注变量类型并抑制构造处的 arg-type 报错
