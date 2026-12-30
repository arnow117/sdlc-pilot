# 工程上下文 · FEAT-repo-discovery 仓库发现与归属定位

- **Requirement** [REQ-repo-discovery](REQ-repo-discovery.product.md)
- **文档状态** 主 Agent 已核准
- **计划 Task** `TASK-repo-discovery-cli` · 仓库根发现、精确定位与初始化防重 · 无依赖
- **规划基线** `external/sdlc-pilot` 的 `main@982529d1090d70ccdb496b1b9f69202de7e4a421` 加已观察到的未提交工作。2026-12-14 核对，复用登记分支 `main` 和当前工作树。

## 当前有效方案

### 架构设计

#### 背景与复用

`scripts/lifecycle_state.py` 的 `_repo_root` 规范化传入目录，`_state_file` 与 `_read_state` 校验该目录的规范状态路径和 JSON schema。`status`、`next_action`、`product_projection`、`feature_projection` 查询当前范围；`initialize` 已有 Git、ignore、legacy hooks 与排他创建检查。组件的生命周期状态仍由同一脚本读取。复用状态解码、选择投影、Git 检查及错误协议，新增薄的仓库范围发现/定位。现有 `backlog.py` 与 `board.py` 的单范围投影、Git 分支登记和 `import-feature` 保持各自接口。额外注册表或构建工具会增加新的权威来源，当前输入已足够。

#### CLI 契约

```text
python3 scripts/lifecycle_state.py --repo <已选根> discover
python3 scripts/lifecycle_state.py --repo <已选根> discover --requirement-id <完整ID>
python3 scripts/lifecycle_state.py --repo <已选根> discover --feature-id <完整ID> --component <相对路径>
```

`--repo` 继续是全局参数，默认当前目录。`discover` 接受至多一个 ID 参数和可选 `--component`。`--component .` 精确指定根状态，其余值使用按原大小写书写的仓库相对目录路径，禁止绝对路径、路径别名、`..`、目录符号链接和越界。`--component` 单独使用可仅查看该归属。Git 工作树模式要求 `--repo` 为已选工作树的实际根；从子目录调用时提示指定该根。无 Git 工作树时退化为所给目录的单根查询，无 Git 元数据时给出相应状态。

新命令输出 JSON。根和组件身份用相对于所选范围的路径表示，根为 `.`；列表按路径稳定排序。`scopes` 至少给出相对路径、状态是否可读、Git 跟踪事实，以及可用时的 Requirement、Feature、ready 数量和现有 `next` 概要。定位时提供匹配路径列表 `matches`，仅 `resolved` 带可用于定位既有 CLI 的单一 `owner`。故障项带路径及稳定原因，输出仅含导航所需记录摘要。

| `result` | 退出码 | 结果与路由 |
| --- | --- | --- |
| `overview` | 0 | 返回状态概览。空列表表示范围内尚无状态。显示结果并等待选定目标，除非已有明确的执行请求。 |
| `resolved` | 0 | 在请求范围内确认唯一归属。以绝对归属路径调用既有 `--repo` 和精确 projection，继续执行仍须满足当前阶段和授权条件。 |
| `needs_selection` | 1 | 同一完整 ID 命中多处，列出 `matches`，返回给用户选择精确组件。 |
| `not_found` | 1 | 可靠读取后没有精确命中。提示核对 ID 或所选组件。 |
| `full_id_required` | 1 | 裸短号（如合成样例 `123`）提示从概览或组件现有查询取完整 ID；禁止补前缀、按后缀或优先级选号。 |
| `blocked` | 2 | 无法确认范围或状态，给出路径与原因，保留能读取的概览；可用 `--component` 只读检查显式选择的健康归属。参数组合不合法沿用 argparse 退出码 2。 |

ID 以既有 schema 做精确匹配。历史记录如使用纯数字作为存储 ID，保留显式 `--repo` 原始投影能力；仓库级归属查找把裸数字当作短号。组件选择是调用者给定的查询范围。

#### 发现与写入边界

- 使用 Git 判定所选 worktree、索引中的状态路径和未合并项，支持 `.git` 为文件的正式 worktree。工作树路径枚举补足索引不可见的规范状态标记，包含尚未跟踪或被 ignore 但确实存在的本地状态，只读取路径元数据直到找到候选。用 NUL 分隔 Git 路径；遍历剪除 `.git`、Gitlink、独立嵌套 Git 根和符号链接目录，发现 `.sdlc-v1` 后直接检查其中的 `state.json`。显式组件查找只做相应路径和状态检查。
- 对候选先审查路径和未合并索引，再复用 `_read_state`。把已跟踪但缺失、冲突、不可读、非法 JSON/schema 或非法状态路径列为故障范围。每个参与范围每次查询只解码一次，概览和定位复用同一内存快照。多范围定位时，任何不能排除的故障范围使结果 `blocked`，同时可返回已知匹配。读取工作树现有字节，包括未提交变更；提交和正式验收条件沿用现有规则。
- `initialize` 在所选目录是 Git 实际根且无根状态时，先使用同一发现规则核对下层，见到已有或可疑组件状态，或枚举失败，就退出 2 并报告冲突路径或枚举原因。保护检查在 mkdir 和排他创建之前，保留既有显式组件操作和原子创建。该检查与发现为当次观测，跨操作接续先核对当前范围。同步和单写者规则沿用阶段协议。
- `/sdlc` 先区分已选归属恢复、已给显式组件和仓库根查询。前两种按现有精确查询/检查点路径处理；其余在已选根调用 `discover`。先解释退出码和结果，再按明确选择读取该归属的必要 `project.md`、准确 projection 引用与当前阶段规则。只有用户已授权初始化、范围确认为空且 CLI 成功时才继续 Onboard；查询本身始终只读。独立调用 Onboard 时也沿用 CLI 的拒绝结果，不接续写根 `project.md`。
- 跨组件登记与验收用既有工程上下文和验收记录表达 [AC-5](REQ-repo-discovery.product.md#用户场景与验收)。现有 `_code_head` / `_implementation_unchanged` 在归属子目录内检查实现，不能代表参与组件的证据仍适用。计划与验证需明确同一完整 HEAD、各参与组件及联合检查；任一参与组件输入在后续提交变化时，按阶段协议重新验证相关组件及联合场景。无新增状态字段、自动组件依赖推断或跨组件验证运行器。

### 实施计划

**最早可检验增量。** 实现者用现有测试 fixture 建立同一 Git 根的两个组件状态，从根运行 `discover`，看到两个归属，并用一个完整 ID 找到正确组件。该纵向切片归属唯一 Task，后续补齐消歧、错误提示、根初始化防重、路由和文档即可同批交付。

**改动范围。** `scripts/lifecycle_state.py`、`scripts/test_lifecycle_state.py`、`skills/sdlc/SKILL.md`、`skills/sdlc-onboard/SKILL.md` 的 init 结果处理、`skills/sdlc/references/lightweight-runtime.md`、`README.md`、`docs/specs/2026-08-10-lightweight-sdlc.md` 和 `CHANGELOG.md`。公开行为的插件版本同步按根维护契约，由主 Agent 协调两个 `.claude-plugin` 元数据文件，发布另按现有授权。README 保持唯一用户指南入口，runtime 参考说明完整 CLI 参数、状态处置和登记/验收例子，顶层技能引用它并给出可直接执行的最短步骤。

**基线复核与停止。** 规划时核对了现有脚本、测试入口和 CLI help，并用旧显式 `--repo` 在 Q 实例查得 `REQ-EXAMPLE-002`，前后五份状态及 Git 工作树快照一致。相同路径已有 `component-import` / `component-branch-registration` 未提交工作，且 `stage-agent-protocol.md` 有并行的工作区清理改动。开始编辑前用 `git status --short`、`git rev-parse HEAD` 和相关路径 diff 确认收入实际开发分支的版本、必要未提交输入和写者交接。在重叠写权未知、已有契约与实际代码冲突、或销毁/迁移状态才可继续时，停止受影响步骤并交回证据，主 Agent 核对后安排。保留其他 Feature、协议清理和 Q 工作树现有改动。

### 工程任务

#### TASK-repo-discovery-cli · 仓库根发现、精确定位与初始化防重

1. 在 `build_parser/main` 接入以上 CLI；围绕既有状态读取和 Git 检查实现候选枚举、统一概览及精确选择。在 `initialize` 现有创建路径前串接根状态保护。保持旧子命令参数、响应与状态格式。
2. 将 CLI 结果对应到 `/sdlc` 根入口和 Onboard；用用户指南串起一次根概览、完整 ID 查询、重复 ID 的显式选择、所选归属继续查询、只读退出和单处跟踪。把失败出口写成具体可观察条件，模型只加载当前归属及当前阶段资料。
3. 用 `scripts/test_support.py` 已有临时 Git fixture 完成下表回归。主 Agent 在候选版本上核对结果及变更范围；真实仓库只执行下述只读验收。

| 验收 | 命令或复现 | 通过判据 |
| --- | --- | --- |
| AC-1 至 AC-4 | `python3 -B scripts/test_lifecycle_state.py` | 退出 0。断言根无状态/根与组件并存、一个状态、当前工作树的未跟踪与已修改记录、重复/独有/缺失完整 ID、裸短号、精确组件与拒绝别名、损坏 JSON/schema 或 unmerged、缺失跟踪文件、不追随链接或跨入独立 Git、根 guard 和新仓库 init、无 Git 单根及旧显式 CLI。用文件字节、存在性和 Git 索引事实证明查询与被拒根 init 无写入。 |
| AC-1、AC-2、AC-4 实例 | 用候选 CLI 对已选 Q 根先查 `discover`，再查 `discover --requirement-id REQ-EXAMPLE-002` 和加 `--component qdroid-examples`，最后用旧 `--repo <Q根>/qdroid-examples product-projection --requirement-id REQ-EXAMPLE-002` 对照。 | 概览退出 0，列出产品上下文的五个归属且无根状态，两个定位退出 0 且 `owner=qdroid-examples`，旧投影显示相同完整 ID。记录 Q 的实际 HEAD、根状态缺失、五份 state 的 SHA-256 与 `GIT_OPTIONAL_LOCKS=0 git status --porcelain=v1`，前后读回一致。规划时已核对 Q HEAD `fc849152ce2fc392b6e2fb1649f18c92a4166209` 的工作树结构、五份 state schema 版本与示例 ID 存在，实施时重新取实际版本。Q 上只运行只读查询。 |
| AC-5 与入口 | 使用 README 示例从概览读到明确归属，再检查同一需求涉及两个组件的示例及恢复决策；`bash scripts/validate-skills`、`git diff --check`。 | 两个命令均退出 0。每个可执行使用路径与实际 CLI help 一致。跨组件示例只有一个登记位置，联合验收包含共同 HEAD、相关组件和联合场景证据，示例中缺证据的情况保持未通过。 |

交回候选 commit 或可核对的工作树 diff、上述命令和退出码、关键结果、未覆盖项，并按既有协议返回 Task 转换请求。真实 Q 无法访问时记录具体缺口，合成用例不能替代真实通过。无需人工操作设备或确认界面。回退使用本增量前的 CLI/技能版本，以已有显式 `--repo` 继续查询，状态无需迁移或回写。

## 实现、验证与评审记录

尚未执行。Plan 接受和 Task 登记后再进入 Build。

## 发布与观察记录

尚未执行。采用 [产品观察计划](REQ-repo-discovery.product.md#发布后观察计划)，技术证据记录候选版本、只读试用与适用范围。
