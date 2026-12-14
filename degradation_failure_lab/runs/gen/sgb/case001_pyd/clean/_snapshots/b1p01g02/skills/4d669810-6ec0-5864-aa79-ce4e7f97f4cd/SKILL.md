---
id: "4d669810-6ec0-5864-aa79-ce4e7f97f4cd"
name: "Pydantic 验证器模式选择"
description: "根据校验需求在字段验证器（annotated 或装饰器写法）与模型验证器（before/after/wrap）之间选择合适的 Pydantic 验证器模式，并给出选择理由与最小代码骨架。用于需要为模型添加自定义校验逻辑、或不确定该用哪种验证器写法时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "模式选择"
  - "字段校验"
  - "模型校验"
  - "验证器设计"
  - "设计"
  - "validators"
triggers:
  - "需要为单个字段添加自定义校验"
  - "需要跨字段或模型级校验"
  - "不确定用 annotated 还是装饰器写法"
  - "需要在 before/after/wrap 之间做取舍"
  - "需要决定用 before 还是 after 验证器"
  - "需要在 annotated 与 decorator 写法间取舍"
  - "需要判断是否应使用 plain 验证器以终止后续校验"
  - "设计字段校验逻辑时确定验证器类型"
  - "需要为字段或模型添加自定义校验"
  - "不确定该用 field validator、model validator 还是 wrap validator"
  - "需要在 Annotated 写法与装饰器写法之间做选择"
examples:
  - input: "需要校验 password 与 password_repeat 是否一致"
    output: "选择模型验证器 after 模式：在模型实例化后比较两个字段，不一致时抛出 ValueError('Passwords do not match') 并返回 self。"
    notes: "跨字段校验属于模型级需求"
  - input: "需要禁止输入中出现 card_number 字段，且应在 Pydantic 处理前拦截"
    output: "选择模型验证器 before 模式：在原始输入阶段检查并抛出 ValueError，理由是该需求针对整个模型输入且需在处理前终止。"
    notes: "before 验证器接收原始输入，需处理非字典输入的情况"
  - input: "需要在字段类型校验前把单个整数转换为列表，并仍希望 Pydantic 校验元素为 int。"
    output: "选择 before 验证器：接收原始输入（Any），将非列表输入包装为列表；需覆盖 tuple 等其他序列类型；Pydantic 仍会对结果执行 int 类型校验。写法可选 annotated 或 decorator。"
    notes: "体现 before 验证器的预处理定位与内部校验仍生效的特点。"
  - input: "需要完全接管字段校验，返回后不再执行任何后续验证或内部类型校验。"
    output: "选择 plain 验证器：返回后立即终止验证，不调用后续验证器，也不执行 Pydantic 内部类型校验。"
    notes: "体现 plain 验证器的终止行为。"
---

# Pydantic 验证器模式选择

根据校验需求在字段验证器（annotated 或装饰器写法）与模型验证器（before/after/wrap）之间选择合适的 Pydantic 验证器模式，并给出选择理由与最小代码骨架。用于需要为模型添加自定义校验逻辑、或不确定该用哪种验证器写法时。

## Prompt

先判断校验范围：若只涉及单个字段，选择字段验证器；若涉及跨字段或整个模型，选择模型验证器。字段验证器优先使用 annotated 写法，需要复用或复杂逻辑时使用装饰器写法。模型验证器在需要访问已实例化模型时用 after，在需要处理原始输入时用 before，在需要包裹式处理或提前终止校验时用 wrap。选定后输出模式名称、选择理由与最小代码骨架。

## Objective

为给定校验需求选择正确的 Pydantic 验证器模式
## Applicable Signals

- 校验逻辑只作用于一个字段
- 校验逻辑需要比较多个字段或整个模型状态
- 需要在模型实例化前处理原始输入
- 需要在模型实例化后基于已解析字段做校验
- 需要提前返回数据或立即抛出错误以终止校验
- 字段需要在类型校验前对原始输入做预处理或转换
- 字段需要在类型校验后对已校验值做进一步处理
- 需要跳过 Pydantic 内部类型校验并立即终止验证
- 需要在 annotated 与 decorator 两种写法间做取舍
- 校验逻辑仅针对单个字段
- 校验逻辑需要访问其他字段或整个模型数据
- 需要在 Pydantic 及其他验证器处理前后运行代码，或需要提前终止校验

## Contraindications

- 仅使用内置字段约束即可满足需求
- 校验需求尚未明确涉及字段级还是模型级
- 仅需使用内置字段约束即可满足需求时，不应引入自定义验证器
- 需要 Pydantic 继续执行字段类型内部校验时，不应使用 plain 验证器
- 需要的是具体实现代码而非模式选择

## Intervention Moves

- 按校验范围区分字段级与模型级需求
- 字段级优先采用 annotated 写法，复杂或需复用时采用装饰器写法
- 模型级在需要已实例化模型时用 after，在需要原始输入时用 before，在需要包裹式处理或提前终止时用 wrap
- 输出所选模式、理由与最小代码骨架
- 先确认内置字段约束是否已足够，避免不必要的自定义验证器
- 若需在类型校验前处理原始输入，选择 before 验证器并覆盖所有可能输入类型
- 若需在类型校验后处理值，选择 after 验证器
- 若需返回后立即终止验证且跳过内部类型校验，选择 plain 验证器
- 在 annotated 与 decorator 写法间按代码组织偏好选择
- 说明所选模式的执行时机、终止行为与需自行处理的边界情况
- 按校验作用范围区分字段级与模型级需求
- 按控制力度区分普通验证器与 wrap 验证器（可前后处理、可提前返回或抛错）
- 在 Annotated 写法与装饰器写法之间按复用性与风格选择

## Workflow Steps

- 识别校验目标：单字段、跨字段还是整个模型
- 识别校验时机：输入处理前、处理后或需要包裹式处理
- 若为单字段，选择字段验证器，并决定 annotated 或装饰器写法
- 若为跨字段或模型级，选择模型验证器，并决定 before、after 或 wrap
- 说明选择理由与注意事项
- 给出对应模式的最小代码骨架
- 确认内置字段约束是否已能满足需求
- 确定验证器类型：before（类型校验前处理原始输入）、after（类型校验后处理值）或 plain（返回后立即终止验证并跳过内部类型校验）
- 确定写法：annotated 模式或 decorator 模式
- 列出所选模式需自行处理的边界情况（如 before 验证器需覆盖 tuple 等其他序列类型）
- 输出选定的验证器模式及理由说明
- 明确校验目标：单字段校验、跨字段/模型级校验，或需要前后处理与提前终止
- 若为单字段校验，选择字段验证器
- 若为跨字段或模型整体校验，选择模型验证器
- 若需在 Pydantic 及其他验证器处理前后运行代码，或需提前返回/抛错终止校验，选择 wrap 验证器
- 根据复用性与项目风格选择 Annotated 写法或装饰器写法
- 输出选定的验证器类型与声明方式及简要理由

## Constraints

- before 验证器运行于模型实例化之前，需处理任意原始输入
- 在 before 验证器中若后续会抛出校验错误，应避免直接修改原值，以免被其他验证器（如 union）看到被修改的值
- after 验证器可访问已实例化的模型字段
- 选择须与校验对象和时机一致
- before 验证器接收原始输入，类型可为 Any，需自行覆盖所有可能的输入类型
- before 验证器处理后，Pydantic 仍会对结果执行字段类型校验
- plain 验证器返回后立即终止验证，不再调用后续验证器，也不执行内部类型校验
- 保持单一目标：只做模式选择，不展开完整实现
- 选择需与校验作用范围和控制力度一致

## Cautions

- before 验证器面对的是原始输入，类型不确定，需自行防御
- 直接修改输入值可能影响后续验证器行为
- 输入数据多数情况下是字典，但在 from_attributes 配置下可能是任意类实例
- before 验证器灵活性更高，但必须考虑每一种可能的输入情况，否则可能遗漏非预期类型
- 选择 plain 验证器意味着放弃 Pydantic 的内部类型校验，需确认这是预期行为
- wrap 验证器最灵活，但会承担更多控制责任，需谨慎使用
- 内置字段约束已足够时不应引入自定义验证器

## Output Contract

- 输出选定的验证器模式（字段 annotated / 字段装饰器 / 模型 before / 模型 after / 模型 wrap）、选择理由及对应最小代码骨架。
- 给出选定的验证器模式（before/after/plain）与写法（annotated/decorator），并附理由说明，包括执行时机、终止行为及需自行处理的边界情况。
- 给出选定的验证器类型（字段/模型/wrap）与声明方式（Annotated 或装饰器），并附简要选择理由。

## Example Therapist Responses

### Example 1

- Client/Input: 需要校验 password 与 password_repeat 是否一致
- Therapist/Output: 选择模型验证器 after 模式：在模型实例化后比较两个字段，不一致时抛出 ValueError('Passwords do not match') 并返回 self。
- Notes: 跨字段校验属于模型级需求

### Example 2

- Client/Input: 需要禁止输入中出现 card_number 字段，且应在 Pydantic 处理前拦截
- Therapist/Output: 选择模型验证器 before 模式：在原始输入阶段检查并抛出 ValueError，理由是该需求针对整个模型输入且需在处理前终止。
- Notes: before 验证器接收原始输入，需处理非字典输入的情况

### Example 3

- Client/Input: 需要在字段类型校验前把单个整数转换为列表，并仍希望 Pydantic 校验元素为 int。
- Therapist/Output: 选择 before 验证器：接收原始输入（Any），将非列表输入包装为列表；需覆盖 tuple 等其他序列类型；Pydantic 仍会对结果执行 int 类型校验。写法可选 annotated 或 decorator。
- Notes: 体现 before 验证器的预处理定位与内部校验仍生效的特点。

## Triggers

- 需要为单个字段添加自定义校验
- 需要跨字段或模型级校验
- 不确定用 annotated 还是装饰器写法
- 需要在 before/after/wrap 之间做取舍
- 需要决定用 before 还是 after 验证器
- 需要在 annotated 与 decorator 写法间取舍
- 需要判断是否应使用 plain 验证器以终止后续校验
- 设计字段校验逻辑时确定验证器类型
- 需要为字段或模型添加自定义校验
- 不确定该用 field validator、model validator 还是 wrap validator

## Examples

### Example 1

Input:

  需要校验 password 与 password_repeat 是否一致

Output:

  选择模型验证器 after 模式：在模型实例化后比较两个字段，不一致时抛出 ValueError('Passwords do not match') 并返回 self。

Notes:

  跨字段校验属于模型级需求

### Example 2

Input:

  需要禁止输入中出现 card_number 字段，且应在 Pydantic 处理前拦截

Output:

  选择模型验证器 before 模式：在原始输入阶段检查并抛出 ValueError，理由是该需求针对整个模型输入且需在处理前终止。

Notes:

  before 验证器接收原始输入，需处理非字典输入的情况

### Example 3

Input:

  需要在字段类型校验前把单个整数转换为列表，并仍希望 Pydantic 校验元素为 int。

Output:

  选择 before 验证器：接收原始输入（Any），将非列表输入包装为列表；需覆盖 tuple 等其他序列类型；Pydantic 仍会对结果执行 int 类型校验。写法可选 annotated 或 decorator。

Notes:

  体现 before 验证器的预处理定位与内部校验仍生效的特点。
