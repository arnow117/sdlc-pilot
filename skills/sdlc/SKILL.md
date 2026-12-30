---
name: sdlc
description: >
  SDLC 总入口与流程路由器。读取 .sdlc-v1/state.json、project.md，以及当前 Requirement/Feature
  引用的产品与研发 Markdown，根据进度和代码改动加载一个主阶段技能与必要角色卡。
  也处理独立请求，如“给这个项目生成自检”“更新项目自检”“检查项目自检覆盖了什么”或“安装项目自检 skill”。
  它负责定位、路由和交接，不代替产品设计、实现、验证、评审或发布。
---

# sdlc — router / handoff

`/sdlc` 读取当前状态、选择阶段、编排受控的阶段执行、验证结果并推进。实际工作仍由阶段技能完成；阶段子 Agent
协作规则唯一见 [`stage-agent-protocol.md`](references/stage-agent-protocol.md)。单个阶段结果不是在已有授权目标内结束编排的信号。

整套阶段技能共用协议中的[运行时选择](references/stage-agent-protocol.md#runtime-selection)：按宿主合同、授权和项目路由选择；T3 进一步派工遵循[适用边界](references/stage-agent-protocol.md#t3-layer-boundary)。只加载所选适配说明。

当当前阶段实际需要使用 Codex Security 时，按其 [依赖检查](references/integrations/codex-security.md#按需检查执行机器)
确认执行机器的可用性；缺少工具或配置时说明缺口并提供安装或配置入口。普通 `/sdlc` 工作不因未选用该工具而检查或提醒；
已选为必要项的安全扫描仍须实际完成或按验证归因报告缺口。

## 1. 唯一目录

目标项目只使用以下结构：

```text
.sdlc-v1/
├── state.json
├── project.md
└── context/
    ├── <requirement-id>.product.md
    └── <feature-id>.engineering.md
```

- `state.json`：Requirement、Feature、Task 的进度与上下文引用；只能通过 `lifecycle_state.py` 修改。
- `project.md`：技术栈、入口、约定、测试命令、surface map、部署线索，以及可选的长期工程上下文索引；由 `sdlc-onboard` 维护。
- `context/*.product.md`：问题、用户场景、业务规则、范围、质量属性和验收条件；由产品侧维护。
- `context/*.engineering.md`：设计、任务、代码位置、测试策略、风险和实施决策；由研发侧维护。

Git 保存历史并负责跨 clone 同步。状态变化可以与相关文档或代码合并为一次正常提交；在交给另一位协作者或另一台机器前提交并推送。

## 2. 入口

仅要求生成、更新、检查或运行目标项目的自检时，按[项目自检的独立请求](references/lifecycles/software-delivery.md#项目自检的独立请求)处理，再决定是否需要进入下列生命周期步骤。

仅要求存量代码审计、体检或改进建议时，先进入 `sdlc-backlog` 的“存量代码审计来源”，按其中引用的方法只读分析；不因审计自动 init、创建 Requirement 或开始交付。已有 tracked 目标的查询、实现与正式评审仍服从当前阶段。选中维护结果并进入生命周期后，再执行下列初始化和项目测绘步骤。

普通正文写入前取得工作树独占写权，以实际 Git 根对每个目标执行 `lifecycle_state.py --repo <根> check-write --path <相对根的目标>`；退出 0 且返回 `writable` 才继续，比较返回的路径身份并在身份、权限或布局变化时重查。无 `--path` 只证明当时的布局条件；返回后不持锁。具体检查和安全创建见[正文写入条件](references/lightweight-runtime.md#生命周期正文写入条件)。恢复已选 Feature 同样适用。受控 `import-feature` 复制原文按[其独立前置条件](references/lightweight-runtime.md#52-从同仓另一工作树导入单项)执行，不授权人工绕过正文检查。

恢复已选且未完成的 Feature 时直接按[阶段协议 §6](references/stage-agent-protocol.md#6-context-and-checkpoints)开始；以下通用启动步骤不先于该恢复路径执行。
明确选中某个 Feature 且其交付或登记回执尚待核对时，即使投影已为 `released`、`next` 为 `done`，
也先按[阶段协议 §6](references/stage-agent-protocol.md#6-context-and-checkpoints)读取可用检查点，
再按[未决交付恢复](../sdlc-ship/SKILL.md#先恢复未决交付)只读核对该操作和现行状态；这不是重启已完成 Feature，也不自行重复交付或登记。

1. 确认目标仓库和请求范围。已选归属或显式组件沿用其精确查询；否则在所选 Git 工作树根运行 `python3 <sdlc-pilot>/scripts/lifecycle_state.py --repo <仓库根> discover`。完整 ID 可加 `--requirement-id <ID>` 或 `--feature-id <ID>`；见[发现与定位](references/lightweight-runtime.md#仓库发现与归属定位)。`overview` 有候选时展示并等待选择；若 `scopes` 与 `failures` 均为空、用户已授权初始化且不是恢复既有工作，则继续步骤 3；`resolved` 才按 `owner` 定位，只读旧组件不代表可在该组件普通写入；`needs_selection` 明确选择组件；`blocked` 报告故障并可指定健康组件；`not_found`/`full_id_required` 核对完整 ID。只有明确执行请求才继续。仅查询进度保持只读，不 init、不自动进入执行阶段。
2. 未纳入已有 Requirement/Feature/Task 的小型、局部、可逆修改，可直接实现并做必要验证，不为此创建完整生命周期记录。用户明确要求完整流程、修改已有跟踪任务，或涉及跨客户端/服务端协同、公共协议兼容性、持久化及并发/恢复风险时，仍走对应 SDLC 阶段；不得拆小任务绕过这些条件。
3. 只有用户已授权初始化且工作树没有已有或可疑生命周期状态，才以实际 Git 顶层为 `--repo` 执行 `lifecycle_state.py --repo <repo> init`；失败时报告原因，不继续写 `project.md`。恢复既有工作缺少必要状态时报告缺口，不以 init 替代恢复。
4. 除已选 Feature 的恢复外，若项目已有源码而 `.sdlc-v1/project.md` 不存在，进入 `sdlc-onboard`。在创建或更新任何生命周期正文前，按 onboard 的输入与边界取得独占写权，以实际 Git 根对每个目标运行 `lifecycle_state.py --repo <根> check-write --path <相对根的目标>`；仅 `writable` 可继续。`discover` 的定位结果不能证明布局可写或迁移已结清，检查失败或身份、布局未知时停止正文写入。
5. 恢复已选 Feature 时，先按[阶段协议 §6](references/stage-agent-protocol.md#6-context-and-checkpoints)定位和核对；其他启动按现有状态读取当前记录引用的上下文。若 `project.md` 列出当前 commit 已验证的长期工程上下文，按需读取相关路径；不要扫描无关历史文件。
6. 其他启动可用 `/sdlc next` 根据当前状态进入下一阶段；已选 Feature 的恢复按协议 §6。

## 2.1 编排执行

默认以 orchestrated mode 执行：

- **主循环**：恢复已选 Feature 先遵循[阶段协议 §6](references/stage-agent-protocol.md#6-context-and-checkpoints)；其他启动由主 Agent 先读取 `next`，随后按唯一的
  [`stage-agent-protocol.md`](references/stage-agent-protocol.md) 形成完整 brief，默认派发一个子 Agent，按协议判断独立实现单元的并行资格，验收其证据、
  执行已有 lifecycle CLI，并重新读取 `next`。方案验收、每次派工或续派前，以及接收结果和继续推进前，主 Agent 必须按
  [派工单位与验收范围](references/stage-agent-protocol.md#dispatch-unit-and-acceptance-scope)履行判断责任。
  执行期间的用户交流、早期产品选择、原授权内连续推进、用户可见进展和最早真实增量
  展示均遵循该协议；本 router 不重复 brief、结果、检查点、并行资格、纠偏或这些行为规则。
- **合格小项目的准备批次**：协议判定合格时，默认优先将 Backlog、Spec、Plan 的准备工作一次派给同一执行者，并逐块接受其原有 canonical 结果和 CLI 请求；
  只有协议列出的具体不适用条件才展开为普通阶段。这只合并派工，不改变本表阶段、状态写入或下游候选的生效条件。资格、恢复和 Task
  登记完整性唯一见协议。
- **停止与模式归属**：`onboard` 需要 `init` 时由主 Agent 先完成。`needs_selection`、缺少用户决策或外部授权、未通过验收、或证据不足时，
  按 protocol 停止依赖缺失证据的状态流转，并在授权和依赖允许时继续独立工作；fail 记录被拒的 Feature 停止派发例外仍适用。只有未处于主 Agent 编排中的独立直接调用才是 standalone mode；已开始的
  编排中，即使直接调用阶段 skill 也继承 orchestrated mode。

## 3. 路由

| 当前意图或状态 | 主技能 | 主要输入 |
|---|---|---|
| 首次理解已有工程 | `sdlc-onboard` | 仓库源码 |
| 存量代码审计、体检或改进建议 | `sdlc-backlog` 的存量代码审计来源 | 明确的仓库/包/分支范围、现有项目事实、代码与决策来源 |
| 捕获、拆分、排序需求 | `sdlc-backlog` | 用户请求、产品上下文 |
| Requirement 尚未 ready | `sdlc-spec` 或 `sdlc-product-design` | `product_context_ref` |
| Requirement ready，尚无 Feature | `sdlc-plan` 或 `sdlc-software-delivery` | 产品上下文、项目上下文 |
| Feature 有未完成 Task | `sdlc-build` | `engineering_context_ref`、代码 |
| Task 全部完成，尚未验证 | `sdlc-validate` | 当前 Git commit、测试命令 |
| Feature 已验证 | `sdlc-review` | validation commit、diff、角色卡 |
| Feature 已评审 | `sdlc-ship` | 已验证 commit、部署配置 |

每次只加载一个主技能。按[阶段阅读索引](references/stage-agent-protocol.md#reading-map)取用 `sdlc-product-design` 或 `sdlc-software-delivery` 的相关方法。角色卡由
[`role-routing.md`](references/role-routing.md) 根据 `project.md` 的 surface map、当前上下文和 Git diff 选择；只有明确相关时才补充角色。

两个正交命令不改变阶段定义：

- `/sdlc loop`：加载 [`build-loop.md`](references/build-loop.md)，串行消费 ready Requirement。
- `/sdlc evolve`：加载 [`evolve-loop.md`](references/evolve-loop.md) 和 `skill-maintainer`，改进 SDLC 技能体系自身。

## 3.1 包内原型方法

[`sdlc-prototype`](../sdlc-prototype/SKILL.md) 是产品和规格阶段在每次开始时主动召回的方法，不是新的 lifecycle stage 或
`/sdlc` 主路由。召回时机、三种选择（使用原型方法、复用已确认足够的基线、说明依据后跳过）的适用条件、制作范围、记录
方式和阶段边界唯一见[包内原型适配](references/integrations/product-prototype.md)；本 router 不复制该判断矩阵。

路由到 product-design 或 spec 时，主 Agent 在形成该阶段 brief 前按该参考完成一次召回判断；需要创建或更新原型时，亦把有界
可写目录和范围写进 brief。直接调用 `sdlc-prototype` 可以独立制作原型；若
它已经属于 tracked 工作，则必须服从当前 stage 和 brief，不能绕过生命周期。

## 4. 状态写入

不要直接编辑 `state.json`。只有不在主 Agent 编排中的 standalone mode 下阶段技能才调用以下命令完成状态变化；
orchestrated mode 下阶段 Agent 只在结果中请求这些变化，由主 Agent 执行：

```text
capture-requirement
revise-requirement
cancel-requirement
mark-requirement-ready
start-feature
add-task
set-task-status
revise-task-dependencies
record-validation
record-review
record-release
retract-release
```

仅在同仓另一工作树保有独立在研项且目标组件缺少该项时，由获授权的主 Agent 按[单项导入](references/lightweight-runtime.md#52-从同仓另一工作树导入单项)执行 `import-feature` 并核对回执。它不属于阶段转换。

`migrate-feature-branch` 是受控的 Feature 分支登记修正，不是普通阶段转换。仅在登记与实际开发
worktree 不一致时使用。用查询时的 `--repo` 明确选择 Git 顶层或已跟踪的组件，另行核对所在工作树的顶层、分支和 HEAD。
主 Agent 先按[开发分支登记迁移](references/lightweight-runtime.md#51-开发分支登记迁移)
完成同一 Feature 写入者交接及迁移审计；确认旧组件或混合布局无法写正文时，按该节使用既有外部交接证据。核对当前 `--help` 参数并执行迁移，再派发新的完整 brief。它不替代
Task、validation、review 或 release 的转换。

`revise-requirement` 只修改尚未绑定 Feature 的 `captured` Requirement；
`cancel-requirement` 只取消未绑定且没有活动依赖方的 backlog 项。两者保留
原 ID 和 Git 历史，不能用来改写已进入交付的需求。

`revise-task-dependencies` 调整同一 Feature 内一个 Task 的依赖集合：先 `--dry-run` 预览影响，
再带 `--expect <preview_id> --reason <理由>` 应用。它不跨 Feature、不恢复已取消的 Task，
也不改写 Task 正文或工程上下文。用法、判据和错误码唯一见
[调整任务依赖与下游复核](references/lightweight-runtime.md#调整任务依赖与下游复核)。

`retract-release` 只用于纠正尚未完成声明发布目标及该目标要求的 smoke、
观测，却误写成 `released` 的记录；发布目标可以是明确约定的源码分发，
也可以是环境部署。它要求说明原因，并把 Feature 恢复为 `reviewed`、
Requirement 恢复为 `validated`。证据写入 Feature 工程上下文或其中已有的稳定引用；若更改已绑定
正文，按指纹和证据适用性规则处理后续引用。Git 保留原记录与纠正历史。普通发布失败不得先 `record-release` 再撤回。

产品或研发正文直接编辑其 Markdown；`state.json` 只保存 `product_context_ref`、`engineering_context_ref` 和进度字段。上下文路径必须是 `.sdlc-v1/context/*.md` 下的仓库相对路径。

## 5. 恢复与交接

- 恢复和交接的加载顺序唯一遵循[阶段协议 §6](references/stage-agent-protocol.md#6-context-and-checkpoints)。
- 当前 worktree 与 Feature 登记不一致时先只读核实身份。授权 Task 工作树按[开发分支登记与迁移](references/lightweight-runtime.md#51-开发分支登记迁移)保留集成登记；身份不明时暂停写入，确实移动整个 Feature 才受控迁移。不得自行 checkout 或把登记值当作全局 Git 分支一致性检查。
- `record-validation` 记录测试时的业务代码 commit；评审和发布始终对应这个实现版本。
- 引用已验收结论（spec ready、plan、validation、review）前，先运行只读 `verify-acceptance` 机械核对该点
  绑定的 context 内容；`stale` 时暂停引用，按原批准及可证明的委托核对有权责任人，再按适用权限显式重记或补验。用法、三态与恢复唯一见
  [验收内容指纹核对](references/lightweight-runtime.md#71-验收内容指纹核对)；语义适用性判断仍按协议执行。
- 验证后允许提交仅修改 `.sdlc-v1/**` 的状态、上下文和证据。若 validation commit 到当前 HEAD 在该目录之外有差异，或业务代码工作树不干净，则回到 build/validate。
- `project.md` 只索引长期工程上下文，不复制其正文；`.sdlc-v1/context/*.md` 只记录当前 Requirement/Feature 的决定、证据和发布后观察。二者通过路径引用协作，不共享状态文件。
- 完成一次跨人或跨机器交接时，给出 Requirement、Feature、分支、当前阶段、下一动作和需要拉取的 Git ref。

本路由器不复制 BDD、领域建模、SDD、TDD、验证或部署方法；这些正文只在对应阶段加载。
