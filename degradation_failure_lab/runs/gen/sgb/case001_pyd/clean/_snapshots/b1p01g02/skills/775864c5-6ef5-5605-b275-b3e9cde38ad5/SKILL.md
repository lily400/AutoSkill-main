---
id: "775864c5-6ef5-5605-b275-b3e9cde38ad5"
name: "Pydantic after 模型级跨字段校验"
description: "使用 @model_validator(mode='after') 在模型实例化后执行跨字段一致性校验，校验失败时抛出 ValueError，成功时返回 self。"
version: "0.1.0"
tags:
  - "pydantic"
  - "model_validator"
  - "after"
  - "跨字段校验"
  - "micro_skill"
triggers:
  - "需要比较多个已解析字段（如密码与确认密码）"
  - "校验依赖完整模型实例"
  - "需要在模型实例化后执行跨字段一致性校验"
examples:
  - input: "模型含 username、password、password_repeat 字段，需校验两次密码一致"
    output: "@model_validator(mode='after')\ndef check_passwords_match(self) -> Self:\n    if self.password != self.password_repeat:\n        raise ValueError('Passwords do not match')\n    return self"
    notes: "校验通过返回 self，失败抛出 ValueError"
---

# Pydantic after 模型级跨字段校验

使用 @model_validator(mode='after') 在模型实例化后执行跨字段一致性校验，校验失败时抛出 ValueError，成功时返回 self。

## Prompt

在 Pydantic 模型中实现 after 模式的模型级验证器：
1. 确认校验需要访问多个已解析字段或完整模型实例，而非单个字段。
2. 在模型类中定义方法并加 @model_validator(mode='after') 装饰器。
3. 在方法体内比较字段值，不一致时 raise ValueError 并给出清晰错误信息。
4. 校验通过时返回 self。
5. 保持方法只做校验，不修改字段值。

## Objective

实现模型实例化后的跨字段一致性校验
## Applicable Signals

- 校验逻辑需要同时读取两个及以上字段
- 校验只能在模型实例构建完成后进行
- 需要返回模型自身以保持链式语义

## Contraindications

- 校验仅涉及单个字段
- 需要在实例化前处理原始输入
- 需要处理任意原始对象而非已解析字段

## Intervention Moves

- 使用 @model_validator(mode='after') 装饰模型方法
- 在方法内比较已解析字段值
- 不一致时 raise ValueError
- 校验通过时 return self

## Workflow Steps

- 判断校验是否依赖完整模型实例
- 定义带 @model_validator(mode='after') 的方法
- 编写跨字段比较逻辑
- 失败时抛出 ValueError 并说明原因
- 成功时返回 self

## Constraints

- after 验证器只能访问已解析字段
- 验证器方法应返回 self
- 校验失败必须抛出 ValueError 而非静默返回

## Cautions

- 不要在 after 验证器中修改字段值
- 错误信息应明确指出不一致的字段关系

## Output Contract

- 返回 self 的 after 验证器方法，校验失败抛出 ValueError

## Example Therapist Responses

### Example 1

- Client/Input: 模型含 username、password、password_repeat 字段，需校验两次密码一致
- Therapist/Output: @model_validator(mode='after')
def check_passwords_match(self) -> Self:
    if self.password != self.password_repeat:
        raise ValueError('Passwords do not match')
    return self
- Notes: 校验通过返回 self，失败抛出 ValueError

## Triggers

- 需要比较多个已解析字段（如密码与确认密码）
- 校验依赖完整模型实例
- 需要在模型实例化后执行跨字段一致性校验

## Examples

### Example 1

Input:

  模型含 username、password、password_repeat 字段，需校验两次密码一致

Output:

  @model_validator(mode='after')
  def check_passwords_match(self) -> Self:
      if self.password != self.password_repeat:
          raise ValueError('Passwords do not match')
      return self

Notes:

  校验通过返回 self，失败抛出 ValueError
