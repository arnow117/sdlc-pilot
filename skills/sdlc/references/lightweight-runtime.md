# Lightweight lifecycle runtime

## 1. 目标

`.sdlc-v1` 只负责跨会话、跨协作者和跨 clone 的最小交接信息。Git 是历史与同步机制，Markdown 是产品和研发正文，`state.json` 是进度索引。

```text
.sdlc-v1/
├── state.json
├── project.md
└── context/
    ├── <requirement-id>.product.md
    └── <feature-id>.engineering.md
```

所有文件都由 Git 跟踪。不要为每次状态变化单独提交；在交接、同步、验证或发布节点，与相关文档和代码一起正常提交。

暂停、跨对话恢复或更换执行环境时，才可额外使用唯一的
`.sdlc-v1/checkpoints/<feature-id>.md`。它不是默认目录成员、进度状态或日志；固定形状、恢复核对和删除条件只见
[`stage-agent-protocol.md`](stage-agent-protocol.md#6-context-and-checkpoints)。

## 2. 职责边界

| 文件 | 保存什么 | 谁维护 |
|---|---|---|
| `state.json` | ID、关系、状态、分支、上下文引用、validation commit、review/release 摘要 | `lifecycle_state.py` |
| `project.md` | 技术栈、入口、约定、surface map、测试命令、风险、部署线索 | `sdlc-onboard` |
| `*.product.md` | 用户问题、场景、规则、范围、质量要求、验收条件 | 产品侧 |
| `*.engineering.md` | 设计、代码位置、Task、测试策略、风险、工程决策与交付摘要 | 研发侧 |

`state.json` 不复制 Markdown 正文；Markdown 不声明进度。进度查询永远读取 state CLI 的输出。

## 3. 初始化

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> init
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> status
```

`<repo>` 必须是实际 Git 工作树根。只有没有旧状态的根可初始化；普通状态写入要求唯一健康根状态。普通正文写入前取得独占写权，并逐个目标执行 `check-write --path <相对根的正文路径>`；不带 `--path` 的检查只证明当时的布局条件，不能证明目标可写。具体条件及身份重查见下节。已有源码的项目随后运行 `sdlc-onboard` 创建 `project.md`。若 `init` 报告旧版 sdlc-pilot Git hook（错误已列出 hook 名与
hooks 目录），只有确认对应文件是旧 sdlc-pilot 运行时的拷贝时，才人工删除并重新初始化；文件含团队自有逻辑或无法确认
归属时保持现状并停止，人工检查并保留团队逻辑后再处理，不自动覆盖或删除团队 hooks。

### 生命周期正文写入条件

以普通方式创建或更新每个 `.sdlc-v1` 正文或检查点前，先取得实际工作树的独占写权，以 Git 根分别执行：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <根> check-write --path .sdlc-v1/context/<文件>.md
```

`--path` 接受相对根的 `.sdlc-v1/project.md`，或 `.sdlc-v1/context/`、`.sdlc-v1/checkpoints/` 下的 Markdown 正文；
不接受 state、其他目录、绝对路径、越界、别名或歧义路径。退出 0 且 `writable` 才能继续。命令逐层检查实际目录项，
拒绝符号链接（含悬空链接）和非普通或多链接叶文件；允许缺失的正常父级，但只检查最近已存在父级的创建权限。
返回的 `checked` 逐项提供存在状态及设备、inode、模式、链接数，用于身份比较；首个不存在路径之后的部分尚未检查。
检查本身不创建正文或父目录，返回后也不持锁。独占写者必须逐层安全创建缺失目录并在每步后重查；新建文件应使用
排他且不跟随链接的创建方式或等效机制。目标或祖先的身份、存在状态、权限或布局发生非预期变化时停止并重新核对，
不能以旧的 `writable` 当作写权。保持独占直至写入完成。

不带 `--path` 时只检查根布局及标准正文入口，并拒绝标准目录或 `project.md` 的链接；它不证明任何具体目标安全。
旧组件、混合或未知布局、未结清迁移和权限失败均停止普通正文写入。`discover` 不能代替写入检查；纯只读查询、
审计和恢复定位无需此检查，也不得为查询自动初始化。分支登记迁移的外部交接证据见 [§5.1](#51-开发分支登记迁移)。

受控 `import-feature` 按 [§5.2](#52-从同仓另一工作树导入单项)检查其工作树锁、pending、身份、文件和回执后复制原文；
这不授权阶段 Agent 或人工绕过上述普通正文写入条件。

## 4. 产品侧

先创建 `.sdlc-v1/context/<REQ-id>.product.md`，再登记 Requirement：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  capture-requirement --id <REQ-id> --title <title> \
  --description <summary> --domain <domain> --priority <P0-P3> \
  --product-context-ref .sdlc-v1/context/<REQ-id>.product.md
```

依赖使用 `--depends-on <REQ-id>`。产品上下文通过确认后：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  mark-requirement-ready --requirement-id <REQ-id>
```

## 5. 研发侧

先创建 `.sdlc-v1/context/<FEAT-id>.engineering.md`，再关联 ready Requirement：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  start-feature --requirement-id <REQ-id> --feature-id <FEAT-id> \
  --branch <branch> \
  --engineering-context-ref .sdlc-v1/context/<FEAT-id>.engineering.md
```

建立与推进 Task：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> add-task \
  --feature-id <FEAT-id> --task-id <TASK-id> --title <title>

python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> set-task-status \
  --feature-id <FEAT-id> --task-id <TASK-id> --status in_progress

python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> set-task-status \
  --feature-id <FEAT-id> --task-id <TASK-id> --status done
```

Task 可带 `--depends-on <TASK-id>`。依赖未完成时不能开始下游 Task。

前置关系是传递的：Task 只有在**整条路径**上的前置 Task 全部 `done` 时才能进入 `in_progress` 或 `done`。
旧图中，即使中间节点已完成，只要上游仍未完成，下游就不得启动或完成。
`feature-projection` 和 `product-projection` 的 `dependency_review` 列出这类不一致：
`stale_completed_tasks` 是已完成但前置未全部完成的下游，`unmet_prerequisites` 是每个未完成 Task 的未满足前置。
`next` 遇到这种图回到 `build`（`stale-task-completion-requires-review`），不会直接进入 validate。

### Task 状态错误输出与恢复

`set-task-status` 的 `LifecycleStateError` 继续在 stderr 首行输出既有错误码，格式为
`lifecycle-state-error: <existing-code>`，退出码仍为 `2`，且不写 stdout。该命令的失败会紧随其后输出一行
`error-details: <JSON>`，供人和调用方判断恢复步骤；其他命令的成功 JSON 和错误输出不因此改变。

JSON 始终包含 `message`、`hint`、`effect`、`operation`、`feature_id`、`task_id`、`current_status`、
`requested_status`、`allowed_next` 与 `state_changed`。可选的 `feature_status` 和 `unmet_dependencies` 分别说明
Feature 已关闭和未完成的前置 Task；`unmet_dependencies` 覆盖直接和传递前置。可选的 `in_flight_downstream` 列出
仍有执行者写权的下游 Task。Python API 继续以原错误码作为 `str(exc)`，详情仅是附加信息。

- `state_changed: false` 只表示明确的写入前拒绝：非法 Task 转换、未完成依赖或关闭的 Feature。`allowed_next` 是当前
  Feature 状态和依赖约束下可行的下一状态，按字母顺序排列，不包含幂等的当前状态；未完成依赖会排除 `in_progress` 和
  `done`，已关闭 Feature 或已取消 Task 则为 `[]`。这类拒绝不会写入 state。
- `state_changed: "unknown"` 表示写入结果无法确认，例如原子替换已经完成后目录同步失败。它不是“没有可行转换”：
  `current_status` 和 `allowed_next` 会是 `null`。先执行 `feature-projection` 和 `next` 的只读查询，再决定是否继续；
  不要根据退出码或错误码名称推断 state 未变化，也不要按旧参数盲目重试。

Task 从 `done` 重新开始必须先走合法的 `done → todo → in_progress`。`done → todo` 会清除该 Feature 的
validation、review 和 release 记录，之后需要重新完成交付检查。重开同时把**受影响的已完成下游**原子退回 `todo`：
它们原本基于旧上游的完成证据，必须重新确认后才能再次完成，收到的 `withdrawn_downstream` 列出被退回的 Task。
`in_progress → todo`（交还写权）同样退回已完成下游。下游仍有执行者写权时，重开被拒绝并列出
`in_flight_downstream`：先让该执行者交还写权，不得用取消代替交还。
上游重新完成不会自动恢复旧下游的信任：下游仍停在 `todo`，须由责任人重新确认。
review 返回 `changes_requested` 时，`next` 会进入
build，但不应自动重开 Task；只有确认需要实现修复时才按上述转换重开相关 Task。validation 为 `fail` 而所有有效
Task 仍为 `done` 时，`next` 仍是 validate，用于补充证据或解决环境问题；`ENV_BLOCKED` 不自动要求重做实现。

### 调整任务依赖与下游复核

同一 Feature 内调整 Task 的先后关系时，先预览影响，再带预览标识应用。依赖集合只能引用本 Feature 内
已存在、未取消的其他 Task；自依赖、重复、环和跨 Feature 引用都被拒绝。取消的 Task 不能恢复，也不能充当前置。

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  revise-task-dependencies --feature-id <FEAT-id> --task-id <TASK-id> \
  --depends-on <TASK-id-a,TASK-id-b> --dry-run
```

`--depends-on` 始终是**完整替换**的目标集合，不是增量；显式传空值 `--depends-on ""` 清空依赖，不得省略该参数。
`--dry-run` 只读：不写 state、不写正文、不改锁，输出原依赖、新依赖和影响清单，并给出 `preview_id`。
影响清单包含直接下游 `direct_downstream`、间接下游 `indirect_downstream`、在途下游 `in_flight`、
需重新确认的已完成下游 `needs_reconfirmation`、不受影响的 `unaffected_tasks` 和可执行步骤 `steps`。

应用时去掉 `--dry-run`，带上预览标识和非空理由：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  revise-task-dependencies --feature-id <FEAT-id> --task-id <TASK-id> \
  --depends-on <TASK-id-a,TASK-id-b> --expect <preview_id> --reason <变更理由>
```

写入在同一个 state 锁内重算 Feature 快照、目标与拟议集合并与 `--expect` 比对；过期或错用的标识一律拒绝，
提示重新预览，不写 state。同一预览并发提交实际变更时，后到者因快照已变而被拒绝。等价重排不写文件。
若预览之后出现新环或新写者，先报告预览失效，重新预览后再处理当前图。
明确拒绝或无法创建临时文件时，`state_changed` 为 `false`。结果为 `"unknown"` 时，先用
`feature-projection` 和 `next` 读回现状，再决定是否重新预览，不要按旧参数盲目重试。

预览与应用遵循同一判据。共同判据包括：Feature 必须处于 `planned`/`in_progress`；目标 Task 必须是 `todo`/`blocked`
（`done` 先按 `done → todo` 重开，`in_progress` 先交还写权）；依赖项必须存在且未取消；不得成环；
下游不能有执行者写权。依赖实际改变时，受影响的已完成下游原子退回 `todo` 待复核；依赖集合与当前一致时
（等价重排）不改变任何 Task 状态，也不使已有成果或交付检查失效。

拒绝时退出码为 `2`，stderr 首行是 `lifecycle-state-error: <code>`，随后一行 `error-details: <JSON>`
含 `message`、`hint`、`effect`、`operation`、`feature_id`、`task_id` 和 `state_changed`。已算出影响范围时还包含 `impact`。
常见错误码：`task-dependency-revision-requires-dependency-set`（缺 `--depends-on`）、
`task-dependency-revision-requires-expect`（缺 `--expect`）、`task-dependency-revision-requires-reason`（缺 `--reason`）、
`task-dependency-revision-requires-reopen`（目标已完成）、`task-dependency-revision-requires-handover`（目标在途）、
`task-dependency-revision-has-in-flight-downstream`（下游在途）、`unknown-task-dependency`、
`cancelled-task-dependency`、`duplicate-task-depends-on`、`invalid-task-depends-on`、
`task-dependency-cycle`、`task-dependency-preview-expired`。

命令只改 state 中的依赖集合与受影响 Task 的状态。变更理由、复核依据、交接和核心问题处置写入 Feature 工程上下文，
由主 Agent 按现有正文写入条件负责；CLI 的状态检查不能代替现场判断。删除依赖会跳过尚未解决的接口问题时，
保留该依赖并继续攻关，不靠改边绕开。

被退回 `todo` 的下游不是从零重做：原验证仍覆盖当前输入和验收条件时，确认依据后沿用成果，重新走
`todo → in_progress → done` 即可；上游改了它依赖的接口时旧证据不再适用，才重开并补做验证。证据不足时保持待核，
不默认通过。旧基线的迟到结果不接收，保留现场由当前写者核对后决定。

### 5.1 开发分支登记迁移

Feature 的 `branch` 是集成开发位置的协作登记，不是 checkout 指令。授权的隔离 Task 工作树核对正式集成根、登记分支、任务身份、落点和基线后保留登记，不迁移整个 Feature。身份不明时只读核实并暂停相关写入。

确实移动整个 Feature 的开发位置时，主 Agent 或独立维护者先让同一 Feature 的活动写入者交接或停止。正常可写布局按[正文写入条件](#生命周期正文写入条件)检查后，在该 Feature 工程上下文的
实施决定/证据中预先保存迁移决定、完整参数、原因和预期 HEAD；随后才可在实际目标 worktree 执行：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  migrate-feature-branch --feature-id <FEAT-id> \
  --expected-branch <stored-old-branch> --branch <checked-out-local-branch> \
  --expected-head <full-current-commit-id> --reason <pre-recorded-decision>
```

命令不 checkout 代码、不接受 Task、不修改 Markdown。它只对未 `released`/`cancelled` 的 Feature 生效：旧登记必须精确匹配
`--expected-branch`，新 branch 必须是不同的、已检出的显式本地分支，当前附着 branch 和完整 HEAD 必须与参数匹配。
它拒绝 detached/unborn checkout、Git 的仓库/index/对象/config 重定向环境，以及缺失或符号链接的工程上下文。
普通工作树和 linked worktree 均可使用。

用与 `feature-projection` 相同的 `--repo` 选择唯一状态根，默认为当前目录。Git 顶层沿用原规则。
若进度在组件内，例如 `packages/app/.sdlc-v1/state.json`，从顶层传 `--repo packages/app`。
命令不搜索父目录、子目录或兄弟组件。即使多个项目有同一编号，也要先核对所选目录和工程正文。
组件路径使用真实目录，不经符号链接或 `..`。组件的 state、关联 Requirement 产品正文和 Feature 工程正文
都必须是该组件内的普通文件，已由同一工作树跟踪、未暂存且无冲突。可保留未暂存的进度和审计记录。
组件所在的 linked worktree 必须在 Git 元数据中登记到当前目录，复制的 linked worktree 目录不可用于迁移。
命令用原始 HEAD 树核对组件索引，包括以 intent-to-add 掩盖的暂存删除。
分支和完整提交号来自该工作树，回执的 `repo_root` 是 Git 顶层，`engineering_context_ref` 仍相对于所选状态根。

既有 state 锁、staged/unmerged 拒绝、文件身份检查和原子替换继续适用；锁内检查旧登记，替换前再核对工作树身份、
组件路径、索引及关联文件。成功时只修改
目标 Feature 的 `branch` 和 `updated_at`，返回旧/新 branch、实际 HEAD、规范根目录、原因、时间和工程上下文引用，不重置
Task、validation、review 或 release。写入前的拒绝保持 state 不变；原子替换后的目录 fsync 或 CLI 输出失败可能已经写入，必须
先只读查询 state 与 Git 再恢复，不能把错误退出自动重试为旧值迁移。成功后读回目标及其他记录，核对差异；正常可写布局按正文写入条件检查，
再把实际回执追加到同一工程上下文。如需纠正，保留实际审计记录并重新决定后续操作，不用旧 state 覆盖现态。

确认所选旧组件的原有状态，或确认旧组件与健康根并存的混合布局时，普通正文仍不可写；若没有未结清的仓库迁移且目标工作树根、所选状态根、分支、HEAD、
state 和工程上下文身份均已核实，先在既有外部交接证据中保存相同的预决策、完整参数、原因和预期 HEAD，
再对所选状态根执行 `migrate-feature-branch`，并在该外部证据中记录实际回执和必要的只读核对。不得为此绕过 pending 标记、
未知身份或不可可靠枚举的路径；相关情况先停止并恢复。布局恢复可写、通过正文写入条件后，将决定与实际回执补记到
工程上下文并引用原外部交接证据。外部证据不改变 state 的唯一权威或授权要求。

显式根 `migrate-feature-branch` 在锁内检查整个实际工作树的状态布局：任一组件状态索引冲突、非规范别名、
跟踪状态缺失、无法枚举或其他身份未知情形均阻断；pending 标记仍阻断。仅因存在身份已确认且健康的旧组件而形成混合布局，
不阻止根登记维护；按上文保留外部审计证据。 对已跟踪组件执行受控维护时，也以实际工作树根执行同样的全仓不确定性检查。

查询和现有 validation/review/release 不要求登记 branch 与当前 checkout 一致；它们仍按被验证实现 commit 的既有规则判断。
若迁移后的实现不同，review/release 仍会要求适用的重新验证，不能借迁移绕过版本检查。

| 执行用途 | 分支与版本如何核对 |
|---|---|
| 只读查询/恢复定位 | 读取 state 和上下文；当前分支不同或 detached 不阻止查询，也不自动迁移。 |
| 开发/Build | 登记 branch 表示 Feature 集成位置。授权 Task 工作树核对身份并保留登记。确实移动整个 Feature 时交接并显式迁移后再派工。 |
| 发布目标 | 是声明的源码分发或部署目标；目标分支可以不同于开发分支，按 validation commit、代码差异和 smoke/观测要求验收，不为发布统一改历史 branch。 |
| detached 验证/评审环境 | 使用明确的实现 commit，继续满足 tracked/clean-worktree 等既有条件；不把 detached 当成待登记的开发分支。 |

派工 brief 分别写明登记的开发分支、实际执行 root/branch（或 detached）/HEAD、执行用途和发布目标；不要用一个 branch 字段替代这些信息。
迁移前保持目标 worktree 身份稳定，等待或停止同 Feature 写入者并处理未验收结果；现有 state 文件锁不锁 Git，也不提供跨 clone 的事务。

### 5.2 从同仓另一工作树导入单项

仅当目标还没有这一项、原工作树保留未提交进度时，由已获授权的主 Agent 或独立维护者使用
`import-feature`。先交接写权，保持两端文件、Git 身份和索引稳定，单独保全来源证据和批准原文。
该命令不切分支、不提交、不签发批准，也不授权业务执行。已有登记的修正仍按 §5.1 执行。

- 两端必须是同一 Git common dir 下不同工作树内相对路径相同的组件。使用真实路径，避开符号链接、
  路径别名和 Git 重定向环境。两份 state 在各自原始 HEAD 树和索引中的普通文件条目须一致，允许未暂存修改。
- 使用普通索引。任一侧 Git dir 存在 `sharedindex.*` 时，命令会在 Git 加载对应索引前拒绝，避免刷新共享索引时间戳。
  如遇 `import-feature-split-index-unsupported`，请使用普通索引且 Git dir 无共享索引文件的工作树。
- 新导入和恢复均须在两端各自的 Git dir 中（`git rev-parse --absolute-git-dir`）取得 `sdlc-worktree.lock`
  排他锁。运行账户须能创建该普通文件，或读写并锁定已有文件。任一侧无法取锁时，命令拒绝执行并报告锁路径。
  两端必须使用不同 Git dir 和不同锁文件。等待期间工作树身份或锁文件变更时，命令拒绝执行。
- 从源投影核实互链 ID、原分支、无外部需求依赖、Feature 为 `in_progress`、验证评审发布均待办，
  两点已有对应绑定的批准快照。产品、工程和检查点分别为组件内
  `.sdlc-v1/context/<REQ-id>.product.md`、`.sdlc-v1/context/<FEAT-id>.engineering.md`、
  `.sdlc-v1/checkpoints/<FEAT-id>.md`，可未跟踪。目标不能有冲突 ID、引用或三条路径的 HEAD、
  索引、磁盘内容。
- 分别用 `git -C "$source" branch --show-current` 和 `git -C "$source" rev-parse HEAD` 取得源分支和完整提交，
  目标同理。用 `shasum -a 256` 核对两份 state 和三份源文件的原始字节，使用已审阅的摘要，
  不要把批准用的归一化指纹填入这些参数。回执目录须全新，父目录已存在且受控，
  位于两工作树和 Git 元数据之外，与目标同卷。文件系统需支持硬链接和目录同步，Git 需支持
  `--no-lazy-fetch`。原因不含凭据。

```bash
python3 "$pilot/scripts/lifecycle_state.py" --repo "$target" import-feature \
  --source "$source" --requirement-id REQ-new --feature-id FEAT-new \
  --source-branch "$source_branch" --source-head "$source_head" \
  --target-branch "$target_branch" --target-head "$target_head" \
  --source-state-sha256 "$source_state" --target-state-sha256 "$target_state" \
  --product-sha256 "$product" --engineering-sha256 "$engineering" \
  --checkpoint-sha256 "$checkpoint" --reason '交接在研项' --receipt-dir "$receipt"
```

持有两端工作树锁后，命令只对目标 state 取状态锁。源 state、三份原文及两端索引只读。命令在私有目录保存
暂存文件和 `receipt.json`，排他发布三份原文，最后原子替换目标 state。仅复制所得 Feature 的 `branch`
改为目标分支。成功输出回执路径、回执及目标后像摘要。
核对全态、三份文件、源端和索引，再用 `verify-acceptance --feature-id FEAT-new` 逐点比较两端结果。
已有漂移原样保留，仍须按 §7.1 处理。后续验证前照常满足跟踪和干净工作树要求。

中断或输出不明时停止写入，先只读核实回执、原参数、两端身份、文件创建身份和摘要。回执记录准备时间，
本身不能证明成功。确认属于同一次操作后，给**原命令**追加 `--resume <已核实的 receipt.json SHA-256>`，
保留原目标前像参数。前像仍在时只继续缺少的发布与替换，后像和三件完整时仅返回
`confirmed_only=true`。回执缺失、材料不全、身份变化或其他不符时保留现场，禁止自动重试、回灌前像或重签。

## 6. 验证、评审与发布

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> record-validation \
  --feature-id <FEAT-id> --result pass --test-command <command>

python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> record-review \
  --feature-id <FEAT-id> --decision approved --by <reviewer>
```

完成[实际交付及目标要求的 smoke 和观测](../../sdlc-ship/SKILL.md)后，由获授权的主 Agent 登记实际交付的 validation commit：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  record-release --feature-id <FEAT-id> --commit <validation-commit>
```

- 验证前，`state.json`、产品上下文和研发上下文必须已经纳入 Git，且 state 没有合并冲突。
- 通过验证前，全部有效 Task 必须完成。
- 通过验证前，已完成的 Task 的整条前置路径必须全部完成；前置被取消的旧图同样不通过
  （`feature-has-stale-task-completions`）。取消不能让仍依赖该节点的任务绕过检查。
- 验证保存当前 Git commit 作为实现版本；业务代码工作树必须干净。
- 验证后可以提交 `.sdlc-v1/**` 来交接状态、上下文和证据；这种提交不使验证失效。
- 评审和发布要求 validation commit 到当前 HEAD 在 `.sdlc-v1/**` 之外没有代码差异。
- 代码变化或 Task 重新打开后，需要重新验证。
- Feature 分支是协作提示；最终事实是被验证和发布的 commit。
- `record-release --commit` 显式登记实际交付并被验证的版本。它必须等于 `validation.commit`；
  不匹配时返回 `release-commit-does-not-match-validation`，不写发布记录。`validation.commit=A`
  而 HEAD 仅因状态/上下文交接变为 B 且全仓等价时，仍登记 A。

### 6.1 记录拒绝时清除的快照

各验收点的指纹快照随对应结论一起存在，记录拒绝或重开时按既有规则清除：

| 操作 | 清除的快照 | 保留 |
|---|---|---|
| `record-validation --result fail` | `validation`、`review` | `plan`、`spec_ready` |
| `record-validation --result pass` | `review`（并重置 review/release 记录） | `plan`、`spec_ready`，新增 `validation` |
| `record-review --decision changes_requested` | `review` | `validation`（即使因追加记录而 `stale`）、`plan`、`spec_ready` |
| `record-review --decision approved` | 无 | 全部，并新增 `review` |
| Task `done → todo` 重开 | `validation`、`review` | `plan`、`spec_ready` |
| `revise-task-dependencies` 退回已完成下游 | `validation`、`review` | `plan`、`spec_ready` |

因此拒绝路径可以先于通过型重记执行：写评审记录使 `validation` 指纹 `stale` 时，
`record-review --decision changes_requested` 仍可成功，它不清掉 `validation.result=pass`，
也不补签 `validation` 快照。

## 7. 查询与恢复

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> status
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> next
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> readyqueue
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  product-projection --requirement-id <REQ-id>
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> \
  feature-projection --feature-id <FEAT-id>
```

`next` 依次查找活动 Feature、未关联 Feature 的 ready Requirement、未关联 Feature 的 captured Requirement，只考虑第一个非空集合。该集合只有一项时直接返回其下一阶段；有多项时返回 `needs_selection`，并按需求优先级、需求 ID 和适用的 Feature ID 排列候选。比如，一个活动 Feature 与几条 ready 需求并存时，继续该 Feature。
恢复加载顺序遵循[阶段协议 §6](stage-agent-protocol.md#6-context-and-checkpoints)；上述查询仍可用于普通只读定位。

`feature-projection` 和 `product-projection` 除 `feature`/`requirement` 外还返回只读的 `dependency_review`：
`stale_completed_tasks` 是已完成但传递前置未全部完成的 Task，`unmet_prerequisites` 是每个未完成 Task 尚未满足的前置。
它是当前可见事实的投影，不是新的进度源，也不写 state。

### 7.1 验收内容指纹核对

四个验收点（`spec_ready`、`plan`、`validation`、`review`）在对应合法操作发生时，把该点实际引用的
product/engineering context 内容快照（SHA-256，`normalization: context-v1`）记入 state：`spec_ready`
绑定该 Requirement 的 product context；`plan`/`validation`/`review` 绑定同一对 product/engineering
context。归一化只排除指定生命周期元数据位置（frontmatter 顶层的 `updated_at`/`status`/`document_status`
单行标量、首个正文标题后的 `- 文档状态：`/`**状态**：`/`**上次确认**：` 整行），其余内容字节敏感参与比较。

引用已验收结论前先做只读核对：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> verify-acceptance --requirement-id <REQ-id>
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> verify-acceptance --feature-id <FEAT-id> --point plan
```

`--requirement-id` 与 `--feature-id` 互斥且必须给一个；requirement 目标只查 `spec_ready`，feature
目标默认查全部四点，`--point` 可选单点。查询不写 state、context、缓存或锁文件，不初始化缺失目录。

结果 JSON 形状为 `{target_type, target_id, result, points}`；`points` 每项是 `{point, result, files}`，
`files` 每项含 `path`、`expected_digest`、`current_digest`（文件缺失时为 `null`）和 `reason`
（`match`/`content-drift`/`ref-added`/`ref-removed`/`missing-file`）。总体 `result` 按 `stale` >
`missing` > `match` 聚合：`stale` 退出码为 1（JSON 仍输出到 stdout），`match`/`missing` 为 0；
argparse 参数错误（缺少选择器、非法 `--point` 等）以 usage/error 形式报告并以退出码 2 退出，不带
`lifecycle-state-error:` 前缀；状态与读取错误沿用 `lifecycle-state-error:` 前缀及退出码 2。消费方应解析
JSON，不靠退出码 0 推断 `match`。

| 结果 | 含义与后续动作 |
|---|---|
| `match` | 该点有合法记录，绑定内容与验收时一致；可继续引用，仍须满足既有测试、授权与代码 commit 绑定条件。 |
| `stale` | 绑定文件内容、路径或引用集合漂移；工具返回结果与退出码 1，暂停依赖该旧结论的工作，列出 `files` 中的漂移文件与原因。按[批准归属与委托](stage-agent-protocol.md#批准型重记独占与读回)核对原批准及权限：原责任人可重新批准，主 Agent 在已有且可证明的委托范围内可复核重记；缺少适用权限时再请求责任人决定。 |
| `missing` | 该点没有指纹记录（旧 Feature 或该点尚未发生）；明示"未绑定内容，未验证当前适用性"，不报错也不阻断既有流程，不当作已核验，不自动补记录。 |

恢复故事：引用批准 → `verify-acceptance` 查询 → `match` 继续、`stale` 暂停并说明差异、`missing`
如实说明未绑定 → 有权责任人按适用批准或可证明的委托显式重记或补验。显式重记只对已有快照的同一验收点生效：

```bash
python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> mark-requirement-ready --requirement-id <REQ-id> --refresh-acceptance

python3 <sdlc-pilot-root>/scripts/lifecycle_state.py --repo <repo> start-feature --requirement-id <REQ-id> --feature-id <FEAT-id> \
  --branch <branch> --engineering-context-ref .sdlc-v1/context/<FEAT-id>.engineering.md \
  --refresh-acceptance
```

#### 选择器与重记参数

按验收点选择适用的选择器：

| 验收点 | 选择器 | 说明 |
|---|---|---|
| `spec_ready`（Feature 尚未登记） | `--requirement-id <REQ-id>` | Requirement 选择器只接受 `spec_ready` |
| `spec_ready`（Feature 已登记） | `--requirement-id <REQ-id>` 或 `--feature-id <FEAT-id>` | 两者均可；Feature 选择器通过其投影核对关联 Requirement 的产品正文 |
| `plan` / `validation` / `review` | `--feature-id <FEAT-id>` | Feature 必须已登记 |

`--requirement-id` 配 `--point plan` 返回 `invalid-acceptance-point`；未登记的 `--feature-id`
返回 `feature-not-found`。两种合法选择器查同一 `spec_ready` 时得到同一产品文件的路径和摘要，
只是 `target_type` 不同，且都不写 state 或上下文。

`start-feature --refresh-acceptance` 要求 `--requirement-id`、`--feature-id`、`--branch` 和
`--engineering-context-ref` 与现有登记完全相同，否则返回 `feature-identity-mismatch` 且 state
不变。已有分支迁移后（例如从 `main` 迁到 `feature/fix`），重记必须传**新登记值**；传历史
`main` 会得到 identity mismatch。原批准正文与授权仍追溯至原点，不因迁移产生新授权。

#### 重记前的核对步骤

重记是批准型操作，按
[阶段协议 §5 的批准型重记、独占与读回](stage-agent-protocol.md#批准型重记独占与读回)执行。
CLI 侧的机械事实：

1. 用上表的有效选择器查询，取得结构化 `files`（每个绑定路径的 `expected_digest`、
   `current_digest` 和 `reason`）。
2. 对仅追加证据的主张，从 `git show <approved-commit>:<bound-path>` 取原始字节，用既有
   `_context_digest` 计算并与 `expected_digest` 比较；不通过当前 HEAD 猜测批准正文。
3. 写者独占由主 Agent 通过既有写者交接确认，不由 CLI 强制。
4. 调用后读回 Feature/Requirement 投影与相应 `verify-acceptance`，逐项比较保存的路径集合、
   `expected_digest`、`current_digest` 和绑定身份。`match` 只表示已存内容等于这次查询读到的
   内容，不能替代与事先核准值的比较。

CLI 的 state 锁和内部多次读取不提供跨核准与写入的原子 compare-and-swap；并发写入造成的
映射误绑定只能靠主 Agent 的独占与读回比较发现，不能靠 CLI 预防。

`--refresh-acceptance` 只刷新既有 `spec_ready`/`plan` 快照：不改变进度、Task 或 Feature 登记身份
（start-feature 重记要求全部参数与现有登记完全相同），不创建新 Feature，不填补 missing 历史，也不
替代未覆盖的验证义务；真正的产品范围变化按既有 backlog 规则新建 Requirement。validation 失败、
`changes_requested` 或 Task reopen 撤销通过记录时同步移除对应快照；重记 spec/plan 不清除下游快照，
让后续核对仍能看到 stale。

指纹是机械漂移检测：`match` 只证明本次读取的 context 内容自验收后未变，不证明测试已执行、批准已获
授权或语义仍覆盖当前要求；语义适用性判断与授权仍按
[阶段协议](stage-agent-protocol.md#context-prose-and-evidence-applicability)执行。并行编辑不受 state
锁约束，核对通过只证明本次读取；正式引用前主 Agent 重查。旧版工具不保证读取含 acceptance 字段的
state，跨机器消费指纹记录前先同步工具版本。

## 8. 两台机器交接

```text
机器 A：更新产品上下文 → Requirement ready → commit → push
机器 B：pull → 创建 Feature/研发上下文 → 实现 → commit → 验证 → 提交 state/context → push
机器 A 或 B：pull → 评审 → 提交 state/context → pull → 发布
```

若两台机器同时修改 `state.json`，使用普通 Git 合并冲突流程处理；不要另外生成第二份状态文件。
# 仓库发现与归属定位

从已选 Git 工作树的实际根执行 `python3 <sdlc-pilot>/scripts/lifecycle_state.py --repo <根> discover`。
该只读查询包含根、已跟踪及本地未跟踪状态，排除独立嵌套 Git 仓库、Gitlink 和符号链接目录；无 Git 时只查所给目录。
`scopes` 的 `path` 相对该根（`.` 为根），含 `tracked`、`readable`、计数和现有 `next` 摘要；故障列在 `failures`。

可加 `--requirement-id <完整ID>` 或 `--feature-id <完整ID>`，两者互斥；可加 `--component <精确相对路径>` 限定单一归属，
单独使用则只查看该归属。组件路径区分大小写，`.` 表示根，不接受绝对路径、别名、`..` 或符号链接目录。
定位严格匹配 ID，不补前缀或推断短号。只有 `resolved` 返回单一 `owner`，将根与 owner 拼成绝对路径，再用该路径调用原有
`--repo ... product-projection` 或 `feature-projection`。无 Git 的既有单根查询仍可使用。

| result | 退出码 | 操作 |
| --- | --- | --- |
| `overview` / `resolved` | 0 | 展示并选择；已解析归属可按请求继续。 |
| `needs_selection` | 1 | 从 `matches` 明确选择组件后重查。 |
| `not_found` / `full_id_required` | 1 | 核对完整 ID 或组件。 |
| `blocked` | 2 | 检查 `failures` 路径；可显式查询健康组件，不能把其他匹配当成全仓唯一。 |

例如先查询 `discover --requirement-id REQ-example`；若两处同名，确认后加 `--component packages/app`，再使用
`--repo <根>/packages/app product-projection --requirement-id REQ-example`。旧组件归属仅供显式只读检查及受控维护；普通写入须先完成受控迁移并使用唯一健康根状态。新跨组件
需求只在根状态登记；在该 Feature 的工程上下文列出参与组件、范围和验收，保留各组件独立构建。
例如同一 Feature 涉及 `packages/app` 与 `packages/service`：记录完整共同 Git HEAD、必要依赖版本、两个组件各自的检查命令和结果、
以及跨组件联合场景命令和结果。缺任一证据或混用不同 HEAD 时不得通过；参与组件输入在后续提交变化后重新验证相关组件及联合场景。

大小写非规范的 `.sdlc-v1/state.json` 变体按实际路径报告并阻止写入，须先检查和恢复；
显式选择只读组件时不探测无关组件，但全仓写入检查仍覆盖所有组件。

根 `init` 在发现已有或可疑组件状态或无法可靠枚举时退出 2，不创建根状态；先检查报出的路径。仅当用户授权且真正空白时初始化。
查询、定位和拒绝初始化不会迁移或合并状态。`migrate-feature-branch` 对根或已跟踪组件按 §5.1 检查实际工作树的状态冲突和身份；`import-feature` 按 §5.2 的独立条件运行；未结清仓库迁移期间所有写入均停止。写入共用工作树 Git dir 内的 `sdlc-worktree.lock`；仓库迁移须持锁建立并清理 `sdlc-repo-migration-pending` 标记。标记存在时只读检查，不手动删除，应先核对迁移回执和恢复程序。Backlog/Board 不将组件投影冒充全仓进度；无 Git 单目录保留只读兼容。正式验证仍遵循现有 Git 和证据条件。
