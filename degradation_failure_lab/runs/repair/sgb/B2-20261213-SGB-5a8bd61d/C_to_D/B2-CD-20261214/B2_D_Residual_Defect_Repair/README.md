# B2 C 到 D 七任务冻结 SkillBank

每项完整正文位于 D_SkillBank 下对应任务的 skills 目录。任务的 skills_manifest.json 保留原注册 UUID 与名称，并绑定本版相对路径和正文 SHA-256。

- [manifest.json](manifest.json) 记录冻结范围、每个文件的摘要及交付状态。
- [task_rule_index.json](task_rule_index.json) 给出源文、版本裁决、条件、动作、例外与优先级。
- [C 到 D 变更记录](C_to_D_change_log.json) 逐行记录变更、问题 ID 与作用文件。
- [源文知识回归](source_knowledge_regression.json) 与 [验收详表](offline_validation.json) 给出离线结果。

本版承接冻结 C 的注册身份。离线检查的对象是知识与规则关系。来源证据不足的事项保持 UNKNOWN。
