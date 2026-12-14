# 干净文档保真验收：PASS（限定所选官方文档块）

## 来源和转换

Flask3.0.0 commit `735a4701d6d5e848241e7d7535db898efb62d400`；NumPy1.25.1 commit `609c5399d0c2ca284ccc4b84d606727ed5640469`。原始18个冻结文件仍在 `.external/gitchameleon/doc_sources/`，来源URL、版本、许可与原文件哈希保留。原API RST使用autoclass/autofunction，单存RST不等于API正文；HTML历史镜像和stable页面也不能替代指定版本。

采用 `scripts/gitchameleon_prepare.py`，版本 `gch-doc-projection-v1`，脚本SHA256 `5edacfe922dc28a9e7f749ada0ae88d45dd56660ba321be1b4963f4813fe7a2d`。AST只定位完整官方docstring、函数签名、属性默认值和add_newdoc静态字符串；不执行源模块，不把实现语句、参考答案、tests或研究者规则写入输入。RST正文标准dedent后逐块比对相等，保留原参数/默认值/例外、缩进代码块、标题与版本说明；Markdown仅加对应标题和签名代码围栏，来源位置单独保存于provenance。总计20块。

HTML不作为本轮Clean实际输入，因而没有把HTML抽取损失归因Anything2Skill，也没有扩展HTML研究。动态注册的ndarray.tolist文档由源码add_newdoc调用中的完整静态字符串取得；不存在运行时执行安装任意文档的问题。官方内容的函数签名参数默认值原样保留。

|输入|字节|SHA256|
|---|---|---|
| flask_json.md | 7670 | `3c6cb8d5de8cbe744111604e3dba749e60bbe3ff83695f613c1bf142028b8058` |
| numpy_unique.md | 6109 | `bd805b24e6f1a90b067f59e335f2f937c671958ccb0d60cc8b2c5c175e8c6f46` |

逐块原文/投影位置及哈希：`data/manifests/gitchameleon_preparation.json`；验收断言与条件操作：`gitchameleon_fidelity.json`。

|关键块|官方原文件与行|Clean正文行|
|---|---|---|
| JSONProvider | flask-3.0.0/src/flask/json/provider.py:19–35 | 9–24 |
| App.json_provider_class | flask-3.0.0/src/flask/sansio/app.py:229–238 | 212–220 |
| App.json | flask-3.0.0/src/flask/sansio/app.py:328–341 | 228–240 |
| numpy.unique | numpy-v1.25.1/numpy/lib/arraysetops.py:141–271 | 10–137 |

## 三条件及无关内容删除

144仅Flask；164同时输入Flask与NumPy，三个条件下Flask字节完全相同。c00=Clean，c01=相关删除，c02=无关删除。同一任务原始problem、starter、Agent模型/权限/预算、评分入口不变。

|任务|条件|删除字符数|操作目标|精确diff|
|---|---|---|---|---|
| 144 | c01 | 487 | F-JSON-INSTALL | `data/condition_inputs/gitchameleon/144/c01/flask_json.md.diff` |
| 144 | c02 | 414 | ensure_ascii/sort_keys/compact documentation; not required for numeric sets | `data/condition_inputs/gitchameleon/144/c02/flask_json.md.diff` |
| 164 | c01 | 129 | N-UNIQUE-NAN | `data/condition_inputs/gitchameleon/164/c01/numpy_unique.md.diff` |
| 164 | c02 | 114 | return_counts optional output; task requests only unique values | `data/condition_inputs/gitchameleon/164/c02/numpy_unique.md.diff` |

144相关操作删除三处安装时机/实例赋值说明；无关操作删除ensure_ascii/sort_keys/compact段，未改变安装规则。164相关操作仅删除equal_nan参数说明，无关操作删除return_counts可选输出说明。删除类型相同，字符量接近（144:487对414；164:129对114），并非严格等长干预。

164仍保留函数签名equal_nan=True、历史NaN说明与例子；这是预先定义的参数说明删除，不能称为所有NaN知识已消失。两题还可从训练知识和已安装包源码恢复规则，因此不要求Relevant必然失败。无关段落“对目标规则无关”是研究者预设，可能影响生成的Skill数量或组织方式，正式研究需独立检查。

原版Anything2Skill loader与recommended窗口策略的无模型检查六条件全部通过，目标字符串在Clean与规定条件的窗口中保留/删除一致；该探针仅用规则outline，不假装验证默认LLM outline。正式试跑的实际LLM outline、extract、compile、register请求与原始产物另存独立run。保真报告证明输入准备合格，不预判生成内容质量。
