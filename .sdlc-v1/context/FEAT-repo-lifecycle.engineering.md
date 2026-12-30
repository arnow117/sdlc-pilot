# 工程上下文 · FEAT-repo-lifecycle 仓库根统一生命周期

## 当前有效方案

本方案按根入口、可逆迁移、QDroid 实际切换依次执行。产品约束和 AC-01 至 AC-09 见 [REQ-repo-lifecycle](REQ-repo-lifecycle.product.md)。SDLC Pilot Feature 登记分支为当前 `main`。QDroid 的实际执行分支、各原 Feature 的登记分支和历史验收提交分别核对。

### 架构设计

#### 背景

根入口 Task 已按方案二统一普通读写路径，并保留显式维护命令的责任与参数。后续一次性迁移复用该实现。遵循 [项目约束](../project.md#工程约定与禁止事项)，沿用 Git、Python 标准库、现有 state v3 和 Markdown。

#### 架构与组件

- **根定位与状态操作**。在 `scripts/lifecycle_state.py` 统一真实 Git 工作树身份和布局判定，将 `init`、普通状态读写、显式维护分流。Backlog/Board 复用只读定位，不能从最近组件状态推断整个仓的进度。覆盖 AC-01 至 AC-03。
- **一次性 QDroid 迁移**。用户确认其他仓无此需求。将现有迁移草稿、专用测试及说明抽到已有私有 `workspace/20261214-qdroid-root-migration/`，迁移完成后在该处归档。工具直接复用当前 Pilot 的 API 与内部原语，按来源作用域把记录归入根或归档，维护可核对的前像和后像。覆盖 AC-04 至 AC-07。
- **QDroid 使用与归档**。根状态只保存保留组件的登记。根项目说明索引两个独立构建入口，归档索引指向原修订或受控私有证据。覆盖 AC-08、AC-09。

#### 关键设计决定

| 候选 | 决定及依据 |
| --- | --- |
| 抽离已写的迁移实现，直接复用 Pilot | 采用。保留已验收的日常根入口、显式维护兼容、工作树锁和 pending 防护。将草稿的多来源合并、切换及恢复逻辑移到私有脚本，直接导入 Pilot 的状态校验、布局枚举、`_worktree_locks`、`_REPO_MIGRATION_PENDING` 及现有文件写入原语。使用现有标准库和测试方式。 |
| 串行调用旧 `import-feature` 或 `migrate-feature-branch` | 现有导入要求不同工作树同相对组件路径、目标无登记且单 Feature 处于特定状态。分支迁移只修改既有 branch。两者继续服务原用法。 |
| 手工编辑 JSON 加 Git 移动 | 无法从现有命令复验输入绑定、审批等价和中断恢复。Git 继续承担历史与提交后的回退。 |

#### 数据模型与原链接

- 根内沿用原 `.sdlc-v1/context/...`、`.sdlc-v1/checkpoints/...` 相对引用和文件字节，移除的是 Git 路径上的来源组件前缀。合并以状态、原 ID 和路径的一一对应为准，重复 ID、大小写别名、目标冲突或依赖落入退役集合时拒绝。全量校验后仅生成一个活跃 state。保留 Task、时间、分支、提交及审批绑定的原值。旧组件 `project.md` 按原版本归档，根项目说明由维护者审阅后输入。
- 根 `.sdlc-v1/migration-map.json` 静态记录文件旧 Git 路径、根新路径或历史定位、原始摘要，以及退役 ID 到 Git 修订和原路径的索引。映射用于解析旧正文，不参与进度或权限判定。私有备份以已核对摘要和条目路径定位，公开 Git 文件不记绝对本机私有路径或敏感内容。
- 原文内相对链接按**旧正文的父目录**归一化，再查映射。迁入正文链接到根新路径，仍在库内的源码、文档链接到当前正确组件路径，历史链接按原 commit/path 用 `git show <commit>:<path>` 或历史浏览入口读取。映射及根项目说明给可直接跟随的入口，根中显示的旧 Markdown 保持原始字节。例子包括 019 的 `../../README.md#设备设置与真实检查` → `dsh-qdroid/README.md` 原锚点、`../project.md` → DSH 原项目说明、Bridge 004 的 `../../../HANDOFF.md` → 根 `HANDOFF.md`。跨出仓库的 019 私有证据按旧基准定位并由证据所有者核对可用性，工具不自动访问仓外。
- `verify-acceptance` 对每个保留点比较绑定路径、预期/实际 digest 和 `match/stale/missing`。移除旧目录后也逐项检查典型链接、锚点、检查点与历史来源。审批指纹匹配仅说明正文相同，验证覆盖仍按旧验证提交及当时范围判断。迁到根后按现有根路径代码核对执行新验证，禁止自动重记、改分支或沿用旧 pass。

#### CLI 与失败模型

| 实际布局 | 入口行为 |
| --- | --- |
| 未初始化或仅有健康根状态 | 普通入口要求选定 Git 顶层。空仓根 `init` 可重复检查，已存在返回拒绝。根单仓沿用根读写命令，显式组件路径返回真实根和重试指引。已迁移仓的显式维护使用根路径并沿用原契约。 |
| 仅有旧组件状态，或既有根与组件状态并存 | 根 `discover` 和显式组件查询用于读取或准备迁移。拒绝普通写入和 `init`。`migrate-feature-branch` 与 `import-feature` 按明确的来源和目标、原作用域及原前置条件执行，混合布局本身不构成拒绝理由。 |
| 损坏、跟踪项缺失或身份不明 | 发现和显式只读检查报告实际路径，拒绝普通写入和 `init`。显式维护继续按原契约核对所涉工作树及来源、目标，无法满足其条件时拒绝。 |
| 新仓库迁移尚未结清或结果未知 | 阻断涉及该工作树的普通写入、`init` 和显式维护写入。允许只读检查与按该次回执受控恢复。 |
| 无 Git 的单目录 | 保留已有单状态只读用法。跳过 Git 检查的前提是可确认不存在 Git，损坏的工作树仍报错。 |

布局判定合并 HEAD（允许 unborn）、索引与磁盘标记，识别暂存删除、unmerged、未跟踪、symlink、嵌套 Git/gitlink 和无权限的区分。现有 `discover` 的精确 ID 与退出码保留。`init`、普通写入、显式维护和仓库迁移共用按真实 Git dir 取得的工作树排他锁，两端显式导入按固定顺序取锁。锁内先检查所涉工作树是否有未结清的仓库迁移，再按入口核对写入条件。普通入口检查布局，显式维护检查原命令的明确目标和前置条件，各自按原写入契约使用 state 锁。Git 和旧版本 CLI 不受这一锁控制，正式切换由主线持有独占写权并核对实际输入。

从 Hansen 仓库根运行 `python3 -B workspace/20261214-qdroid-root-migration/migrate_repo.py --repo <实际Git根> <动作>`。脚本从现有 `external/sdlc-pilot/scripts` 的固定路径直接导入 `lifecycle_state`，以抽离后核准的 Pilot 文件摘要校验来源。四个动作沿用草稿参数与退出语义。

| 动作 | 输入与可观察输出 |
| --- | --- |
| `plan` | 重复 `--keep <组件>` / `--retire <组件>` 显式覆盖各旧作用域。传 `--before-manifest <before.json>`、`--before-archive <tar.gz>`、`--project-file <已核对的根说明>`。只向 stdout 输出确定性 JSON，含根/工作树、分支、HEAD、索引及相关输入摘要、前后映射、两类 ID、审批比对和 plan SHA-256。 |
| `apply` | 同一输入加 `--expect <plan SHA-256>`。首跑重算预演内容，持锁核实身份及输入后才发布。重跑仅识别同一回执的结果或继续可核实的缺步。输出实际结果、根状态摘要和原记录核对结果。 |
| `inspect` / `rollback` | `--expect <plan SHA-256>` 绑定同次记录。尚无回执时，`inspect` 用同一组预演参数核对前像。有回执时只读报告可确认中间态、完整后像或未知。`rollback` 仅在原 Git 与后续写入边界可核对且具体路径无外来变化时恢复原布局，输出恢复后逐项对照。 |

成功退出 0。输入冲突、身份漂移、IO 错误或结果未知退出 2，显示路径、原因和下一步。真实预演固定同目录现有 `before.json`、`before-sdlc.tar.gz`、核准后的 `project.md`、脚本与导入的 Pilot 实际版本和摘要、目标工作树身份与索引，以及两保留、三退役的明确清单。`apply` 按同一预演摘要复核。备份只流式读取普通成员，逐项核对清单、模式、摘要、路径规范和边界，拒绝重复、越界、软/硬链接及未清点的额外来源。回执及 pending 仍位于目标工作树的 Git dir，沿用已验收的拦截契约。

#### 切换与回退

1. 持锁确认预演及现有来源，先持久化带计划身份的待迁移回执，再同卷准备后像。未结清期间按布局表阻断写入。排他建立根目录和文件，校验实际文件后发布最后一项 `state.json`，再逐个移走已确认的旧 `.sdlc-v1`，以同卷排他暂存保留原目录。记录可证明归属的文件身份并核对父目录同步，目标被占用或归属未知时停止。使用现有备份恢复，不建第二份 QDroid 备份。
2. 发布根和移走旧目录之间，普通选择与写入保持阻断。确认后像及可恢复依据后解除待迁移标记，只清理此次可确认归属的暂存物，留回执供读回。索引或 HEAD 仍含旧状态时，普通写入继续阻断，`inspect` 和显式只读根投影供验收。主线按现有 Git 授权接收根布局，核对旧路径删除与根上下文跟踪。CLI 不改索引、分支或历史。
3. 中断时先只读核对回执、前后摘要和可归属路径，差异无法解释时停止。提交前回退只逆转本次确认的文件，源目录优先原位恢复，必要时按已核验的备份成员恢复。采用 Git 后由主线按已授权的 Git 回退路径逆转已接收的迁移与退役变更，再对照备份逐项恢复确属迁移前的未提交生命周期文件。禁止覆盖后来编辑、重写历史或用全树 reset/clean。实测文件系统不支持所需同卷与排他语义时暂停对应切换。

#### 需求覆盖与验收归属

| 产品验收 | Task | 计划验证 |
| --- | --- | --- |
| AC-01 至 AC-03 | `TASK-repo-lifecycle-root` | Agent 从实际 CLI 做空仓根、根单仓、组件拒写、旧组件只读、混合/异常和旧显式维护回归，比较状态、上下文和索引。 |
| AC-04 至 AC-07 | `TASK-repo-lifecycle-migration` | Agent 在 Git fixture 预演、注入故障、恢复、回退并逐项核对原文、审批与历史。真实 Q 的输入和后像另见下一个 Task。 |
| AC-08、AC-09 | `TASK-repo-lifecycle-qdroid` | Agent 验证实际 ID、归档、路径、独立构建和联合证据。主线读回并接收预演与真实变更范围，作为实际切换的授权条件。 |

### 实施计划

#### 背景与基线

- SDLC Pilot 实际 `main@982529d1090d70ccdb496b1b9f69202de7e4a421`，2026-12-14 核对。根入口 Task 已验收，迁移 Task 在研，草稿的 CLI、测试及说明待抽离。以根入口验收快照和当前相关 diff 区分归属，保留此前增量。产品 `spec_ready` 摘要为 `24988e2908ba7d009e58e868e0f9e0a639ae727a1f13583bdd88388d39e99d13`。
- 真实目标是 `workspace/20261110-qdroid-main-merge`，`codex/dsh014-bridge-compat@fc849152ce2fc392b6e2fb1649f18c92a4166209`，linked worktree。现有两个私有备份的归档摘要、73 个文件字节及模式已与清单和现地核对，三退役 Git tree OID 匹配。现地有 77 修改、3 删除、298 未跟踪，未把 HEAD 当磁盘前像。预演须重新核对索引、全部生命周期路径及写权。
- 开发登记原值有 `codex/bootstrap`、`codex/dsh-qdroid-simulator`、`codex/dsh-t1-bridge`、`codex/dsh014-bridge-compat`。019 为暂停的在研 Feature，原产品/工程正文尚未跟踪。012 的 `7a261b6cb6ae4e3464695317b8b6a9bae398667d` 可经 `refs/heads/codex/dsh-t1-bridge` 找到，非当前 HEAD 祖先。主线读回时检查四类值、019 派工禁止和 012 旧 ref 的可达性。

#### 实施阶段与风险

串行执行根入口 → 可逆迁移 → 真实 Q。最早可检验结果在第一个 Task，通过新的普通 CLI 在空 Git 根执行 `init` / `status`，再从子目录尝试 `init`，确认退出 2 且目录无新增状态。迁移能力接入 Q 前，先通过合成 Git fixture 的真正 CLI 闭环及故障注入。受控切换依据上节，真实 Q 达不到输入或写权条件时停在只读预演。

### 工程任务

#### TASK-repo-lifecycle-root · 仓库根入口与误写防护

- **依赖及写域** 无依赖。允许编辑 Pilot 的 `scripts/lifecycle_state.py`、`scripts/backlog.py`、对应 `test_lifecycle_state.py` / `test_backlog.py`，以及根 `README.md`、`CHANGELOG.md`、`docs/specs/2026-08-10-lightweight-sdlc.md`、`skills/sdlc/SKILL.md`、`skills/sdlc-onboard/SKILL.md`、`skills/sdlc/references/lightweight-runtime.md` 的直接入口说明。按维护规则评估版本变化，发布文件由主线依其授权安排。
- **交付及检查** 落实布局表和写锁边界，同步普通、兼容及诊断用法。根单仓、组件显式维护、linked worktree、嵌套 Git/gitlink、无 Git、损坏及混合布局用 fixture 回归。普通入口覆盖 `init` 和已存在记录的 mutation，旧状态用旧格式 fixture 准备。保留原显式维护用例的合法/非法输入及断言，包括 `test_component_cli_two_writers_only_update_selected_registration` 和 `test_linked_component` 选择器下的用例。用 `python3 -B scripts/test_lifecycle_state.py`、`python3 -B scripts/test_backlog.py`，期望退出 0。若必须改显式维护既有语义才能实现根入口，停止并归还主线定案。

#### TASK-repo-lifecycle-migration · 可逆迁移命令与测试

- **依赖及写域** 依赖根入口已验收。私有写域为已有目录内的 `migrate_repo.py`、`test_migrate_repo.py`、`README.md` 的迁移说明及此 Task 的隔离测试证据。复用现有草稿与夹具。Pilot 写域仅用于撤回本次迁移专用增量，真实 Q 保持只读。
- **撤回范围** 从 Pilot `scripts/lifecycle_state.py` 移出 `migrate-repo` 参数、分发、退出判断、`_repo_migration_*` 及仅被它们使用的依赖，从 `scripts/test_lifecycle_state.py` 移出 `RepositoryMigrationTest` 和其专用夹具。从 `README.md`、`CHANGELOG.md`、`docs/specs/2026-08-10-lightweight-sdlc.md` 和 `skills/sdlc/references/lightweight-runtime.md` 撤回专用入口、分发说明、迁移与恢复教程和相应链接。保留 `check-write`、通用根布局、锁、pending 防护、显式维护行为及对应测试说明。按已验收根快照和实际 diff 核对归属，保全其他已有改动。
- **交付及检查** `python3 -B workspace/20261214-qdroid-root-migration/test_migrate_repo.py` 在临时 Git fixture 验证四个动作。沿用两保留、一退役、未提交正文及现有故障注入，覆盖旧引用、审批三态、索引与磁盘漂移、非法归档、中断恢复和回退。比较原文件、索引和 Git，确认无覆盖或双写。Pilot 运行根回归、`bash scripts/validate-skills` 与 `git diff --check`，核对公共帮助及入口无迁移专用命令。任一必要证据缺失时停止真实切换。测试只清理本次创建的夹具。真实迁移验收并核清 pending 后，将工具、专用测试、说明和核准证据留在同一私有目录归档，仅清理本次可确认的临时物，保留原备份与回退所需记录。

#### TASK-repo-lifecycle-qdroid · QDroid 预演、受控切换与同版联验

- **依赖及写域** 依赖迁移工具通过验收。主线完成设计接收、工具验收、实际预演和范围读回后，才开放真实工作树写入。范围为根生命周期产物、五处旧生命周期路径、三个授权退役目录，以及根 `AGENTS.md`、`README.md`、`HANDOFF.md`、`docs/{index,development,architecture,provenance}.md`，`qdroid-bridge/{README.md,AGENTS.md,docs/usage.md,docs/integration-boundary.md,protocol/bundles/README.md}`，`dsh-qdroid/{README.md,docs/main-integration.md}`，`.repo-context/{manifest.yaml,evidence.json}` 和 `.claude/skills/maintain-repo/`。另仅修正 `dsh-qdroid/docs/robot-task-v1.md`、`qdroid-bridge/planner/drafts/b003-t15/README.md` 的生命周期链接，保留原合同与归档正文。主线核准实际指令差异后才接入生效规则。
- **预演与退役** 用私有迁移入口和上文固定输入预演，按 DEC-001/002 对比完整 ID 清单。旧 `AGENTS.md` 和 HappyClaw `CLAUDE.md` 留历史引用，当前指令、命令索引和旧协议示例链接改到保留组件或固定历史目标。旧派生索引按当前候选核对并刷新或明确 stale。审计保留组件的 manifest、lock、构建/测试、固定工件和许可证。重点有 Bridge usage 的 HappyClaw 入口、退役模块 `LICENSE` / `THIRD_PARTY_NOTICES.md`、保留组件 vendor/asset notices。删除前逐路径比对授权 tree OID、索引及磁盘，确认无外来的修改、未跟踪或忽略内容。发现这些内容、文档重叠改动或退役依赖未处置时停相关写入。备份承载生命周期，退役源码与文档的回退从原 Git tree 精确恢复。
- **切换与联验** 只采用获准预演的 digest，读回根、归档、原字节、审批及典型链接。切换与退役差异独立可追回。脏工作树可受控迁移状态。正式验证须由主线固定同一候选 HEAD 并满足现有代码干净度约定，保全未获准纳入的 WIP。候选未就绪时停在迁移证据，AC-09 待真实验证。
- **实际检查** 从 Bridge cwd 以 `uv.lock` 及其 Python 3.10 环境运行 `.venv/bin/python -B scripts/build_rpk.py --profile bridge --output-dir <新隔离产物路径>`，核对结束码 0 和 RPK/manifest 摘要。DSH cwd 以锁定 Node、依赖和固定协议输入执行 `npm run typecheck`、`npm run build`，均退出 0，保存 buildId 与 manifest。联合从 DSH cwd 执行 `node scripts/run-dsh-fixture-v04.mjs --host 127.0.0.1 --web-journey` 的现有离线方式，按脚本核对 `DSH_T01_OFFLINE_ROOT`、`DSH_T01_BRIDGE_ROOT`、`DSH_T01_PYTHON`、`DSH_T01_DEPENDENCIES`。需退出 0、报告 `passed`、已装 DSH 及 Bridge fixture 摘要一致，观察 submit/query/cancel 和自有资源清理。报告绑定同一 HEAD、两个实际 cwd、锁及产物摘要。缺固定输入、实际运行或同版证明时报告受阻。019 研发、实体设备及发布仍依产品范围外约束。

## 验证与观察记录

根入口验收已记录。抽离后的工具验证、真实切换及 QDroid 联验待执行。观察窗口、负责人及反馈路径沿用 [产品观察计划](REQ-repo-lifecycle.product.md#发布后观察计划)。
