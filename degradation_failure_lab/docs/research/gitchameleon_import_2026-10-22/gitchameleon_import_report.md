# GitChameleon 2.0 接入报告

记录更新：2026-10-22T08:09:35.380514+00:00。工程：`D:\AS\AutoSkill-main\degradation_failure_lab`。本轮仅144/164，未启动全题库实验。

归档已完成；Docker与官方正反Oracle、干净文档保真、原生Agent零请求安装/记录验收均通过。真实模型试跑状态以 `pilot_run_report.md` 为准；当前完整判分链路 6/6。

## 冻结与许可

- 官方仓库：https://github.com/mrcabbage972/GitChameleonBenchmark，commit `3a1b6045a6b2a276bd24d715589cb041f8eccb93`。
- 下载地址：https://codeload.github.com/mrcabbage972/GitChameleonBenchmark/zip/3a1b6045a6b2a276bd24d715589cb041f8eccb93。
- 原始ZIP SHA256：`e256c3698930359aada6020d6c0607ef94a663d9bf50c7b95eda1d20499c1ee7`；解包原始文件 678 个，逐文件清单 `archive_manifest.json`。
- `upstream/dataset/dataset.jsonl`：328条原始任务，SHA256 `978c7c581cad399989cb8399ec208ddd0edb6260ef576b3ce442aeaae455609e`。保留problem、starter、参考解、tests原文，未改写。
- 仓库许可证Apache-2.0，原始LICENSE SHA256 `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`；文档投影分别保留Flask与NumPy BSD-3-Clause原许可证。没有把整个网站声明为已冻结。
- 原始档案：`D:\AS\AutoSkill-main\degradation_failure_lab\.external\gitchameleon\3a1b6045a6b2a276bd24d715589cb041f8eccb93`。`selected_original_rows.jsonl`仅按ID过滤原始行字节，不改写字段，供可信环境准备使用。

## 目录与职责

```text
degradation_failure_lab/
  .external/gitchameleon/
    3a1b6045.../                   # 可信区，Git忽略
      source_archive.zip          # 官方原始下载
      archive_manifest.json       # 来源、SHA、许可、678个文件清单
      upstream/                   # 完整官方原题、参考解、隐藏测试、评测代码
      selected_original_rows.jsonl# 两条原始行，仍含Oracle字段，禁止给Agent
      venvs/                      # 官方create_venvs建立的两个环境
      venvs.tar                   # 保留Linux符号链接的环境快照
    doc_sources/                  # 审计冻结的18个官方源文档/源文件
  data/raw_sources/gitchameleon/
    prepared/                     # 通过保真的Clean Markdown，非整个文档站
    licenses/                     # Flask、NumPy原许可证
  data/manifests/                  # 两个来源清单、20块行映射、保真记录
  data/condition_inputs/gitchameleon/{144,164}/{c01,c02}/
                                  # 删除后的输入、精确diff；Clean复用prepared
  cases/case{144,164}_gch/         # 研究者规则注释/三条件清单，禁止给Agent
  configs/gitchameleon_pilot/      # 统一Agent参数、验收门
  configs/credentials.json         # 非秘密凭证映射
  scripts/                        # 文档投影、固定凭证入口、单次试跑入口
  downstream_eval/tasks/gitchameleon_{144,164}_v1/
                                  # 仅公开输入与任务环境构建上下文
  downstream_eval/integration/     # 薄观察器；上游Agent代码不改
  runs/gitchameleon/import-20261022-001/
                                  # 环境命令、失败尝试、零模型记录、Agent/Oracle结果
  runs/case{144,164}_gch/{c00,c01,c02}/<run_id>/
                                  # 独立输入快照、空SkillBank、registry、全部生成产物
  results/exports/<run_id>/        # 原有只读验证/追踪导出
  docs/research/gitchameleon_import_2026-10-22/
                                  # 本轮五份交付报告，Git忽略，禁止给Agent
```

## 隔离与持久凭证

Agent公开JSON只含 example_id/python_version/library/version/problem/starting_code/additional_dependencies，逐项等于原始字段；不含参考解、任何tests、完整题库、api_calls、审计或规则注释。Agent只得到原题、starter、固定包环境和对应原版生成的全部Skill包。评分在Agent结束后由可信进程调用原版 `process_record`，没有测试反馈到同次Agent。

官方评测镜像保留可信资源；派生Agent基础镜像移除 `/app` 及缓存，只打入环境tar；任务构建上下文没有官方评测文件。原生试验的宿主挂载严格限定对应trial的agent/verifier/artifact日志目录；没有项目根、Oracle目录或Docker socket。网络采用固定Harbor官方no-network侧车策略（空allowlist的受控TCP出口）；真实HTTPS获取失败已验证。该模式允许官方DNS等基础流量，不宣称物理断网。包源码及docstring检查在三条件下一致允许，可能补偿文档缺失。

`.external/`、所有runs、exports已在原有Git忽略范围；新增显式忽略本轮日志与报告目录。`git_resource_isolation.json`确认可信资源未跟踪。保留原有未提交改动，没有提交或推送。

智增增凭证原先就在 `%LOCALAPPDATA%/AutoSkill/credentials/zhizengzeng.dpapi`，并未丢失。现固定到 `configs/credentials.json` 和 `scripts/Invoke-ProjectCredential.ps1`；入口自动用Windows CurrentUser DPAPI读取，只在命令生命周期设置进程变量，结束后恢复。已验证CheckOnly和Action路径，不打印/持久化明文密钥。`scripts/Invoke-GitChameleonPilot.ps1`自动调用该入口；单次锁避免重发。DeepSeek继续使用现有DEEPSEEK_API_KEY配置。

## 工程变更边界

复用原始Anything2Skill生成（ECNU-ICALK/AutoSkill commit `94c47ca488d4ba4117d20272e66d49b9877e68cf` 的138个核心文件重新哈希一致）、原有runner/观察器/导出、官方Harbor 0.24.0 Terminus2（commit `2de4605b9404eada7d341388291e6e469c90330b`）和GitChameleon官方setup/process_record。接入只新增来源、任务、条件、格式投影、日志与限额适配；case增加可选execution_gate，source增加可选provenance校验；多文档退化允许未修改的共同文档，但拒绝全语料与Clean相同。没有新增Skill生成算法或手工修补Skill。

7项接入测试与全catalog验证通过。原有test_framework的固定单case枚举断言在旧的5个case上已过时，另外短临时目录前的Windows路径超限曾报错；这些与本次目标无关，保留证据且未修改旧测试。最终检查详见本轮日志。官方Anything2Skill源码与官方题库/测试逐文件哈希应保持不变。

收尾时清理了本轮新Agent配置中误带的旧Git任务元数据（task_id、gold_skill_id和未使用的审批变量名）。六条件运行期间的实际配置原件保存在 `runs/gitchameleon/import-20261022-001/agent_profile_used_during_pilot.json`，哈希与收尾说明在 `integration_finalization.json`。模型、预算、工具、终端及原任务输入未因此改变。task_protocol中的PENDING验收注释也在全部运行结束后更新为PASS；原始开跑前协议快照保留。试跑门现已关闭为BLOCKED_AFTER_PILOT，防止误启动重复实验。
