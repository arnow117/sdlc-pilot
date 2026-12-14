---
name: sdlc-plan
description: >
  工程规划阶段。把 ready Requirement 转成一个 Feature、研发上下文和可执行 Task，
  先评估复用现有实现或成熟依赖，再明确设计、代码位置、依赖、测试策略与风险。
distilled-from: [Zts0hg/codexspec]
---

# sdlc-plan — Engineering planning

如需创建或更新 `.sdlc-v1` 正文或检查点，先按[生命周期正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)取得独占写权并对每个目标通过根 `check-write --path <相对根的目标>`；纯只读查询与审计无需此检查。

## Orchestrated mode

遵循 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md)。规划阶段的 Agent（`plan`）返回有界分析和工程上下文候选；
主 Agent 解决冲突，形成唯一的当前有效方案，再验证并执行 `start-feature`、`add-task` 等请求。分析稿不独立生效。
Feature 特有发现留在工程上下文，产品行为更新产品上下文；只有已变化的稳定项目事实才作为 `project_candidates` 返回，
其余跨 Feature 的 SDLC 通用改进才提议 `/sdlc evolve`。
返回前检查 `lifecycle_state.py start-feature --help` 并只使用 brief 中的参数 contract：`start-feature` 不接受
`title`；Task 标题只属于后续 `add-task` 请求。
准备批次中，本阶段只形成候选 Feature 与完整计划 Task 集合。主 Agent 接受并应用前面的块后，仍须逐项核对并登记全部 Task、
标题和依赖，不能因 `next` 已出现 build 而提前实现。

## 输入

- ready Requirement 及其 `product_context_ref`。
- `.sdlc-v1/project.md`。
- `product_context_ref` 中记录的方向来源、当前绑定产品决定与验收条件、预期结果、成功指标和观察约束。
- 当前代码、测试和相关接口。
- 当前依赖清单、框架配置和可复用组件。

## 流程

1. 按 [`sdlc-software-delivery` 入口](../sdlc-software-delivery/SKILL.md)选读规划方法；用户可见改动按 [§11](../sdlc/references/lifecycles/software-delivery.md#11-global-usage-document-story-and-parameter-contract)标明受影响的 usage 入口、故事/场景、参数来源和实际使用验证范围，内部改动则记录不适用理由。涉及跨 Feature 长期有效的架构约束时，按 [`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)定位适用条目、确认来源和当前范围；本阶段不批准长期正文。
2. 选择 Feature ID 与实际工作分支。登记 branch 后若需改到另一实际开发 worktree，遵循
   [`lightweight-runtime.md` 的开发分支登记迁移](../sdlc/references/lightweight-runtime.md#51-开发分支登记迁移)：
   按该节在工程上下文或既有外部交接证据中预先记录决定和预期 HEAD，由主 Agent 在同一 Feature 写入者交接后受控执行；不要在当前有效方案中把 branch
   写成 checkout 指令或另设进度状态。
3. 在自定义设计和 Task 拆分之前完成复用评估，同时按[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)检查能否简化和哪些前提需要先验证：
   - 需要外部事实或比较外部候选时，先按[调研上下文](../sdlc/references/research-context.md)
     记录决策问题、目标、约束和会改变选择的未知项；这不把调研变成小型局部修改的必经步骤。
   - 依次检查当前代码库的相近实现、现有依赖已提供的能力、官方维护的扩展或框架；只有前三项不足时才扩大外部检索。
     比较方案时按所需能力从已配置的相关知识库召回候选、旧决定及反例，按调研上下文核对当前版本的适用性。
   - 非简单功能最多比较三个可行候选，按需求覆盖、扩展方式、集成与迁移成本、维护活跃度、许可证与供应链风险、可测试性判断。
   - 选择 `复用现有实现`、`扩展现有依赖`、`引入成熟依赖` 或 `自研`；自研必须记录现有方案不能满足的具体缺口。
   - 小型局部修改不做广泛调研，但仍在研发上下文用一行记录“不适用”及原因。
   - 产品上下文引用原型时，按 [sdlc-prototype 包内适配](../sdlc/references/integrations/product-prototype.md)
     评估组件、token、fixture 或代码复用，并将适用的 confirmed 原型场景映射为生产验收与正式验证；原型本身不代替该验证。
4. 创建或实质更新 `.sdlc-v1/context/<feature-id>.engineering.md` 中的当前有效方案，记录：
   - Requirement 与验收条件映射；
   - 长期方向来源与本 Feature 的预期结果；
   - 现状代码位置、约束、关键假设和低风险默认值；会影响设计或验证时，明确本版支持的部署形态、组件组合和暂不支持的环境；高风险歧义先确认；
   - 规划基线与相关工作区事实、亲自核对的必要现状摘录和范例、完成检查的期望结果、Task 特有停止条件；记录方式见工程模板，基线复核与 STOP 语义唯一遵循阶段协议。缺少验证基线时，先界定哪些风险实际依赖它，将必要准备纳入依赖，不以无关基础工作推迟最早真实增量；
   - 复用评估：需求、候选、证据、决定及未采用方案；
   - 可选原型的路径、版本和覆盖场景，以及实现/复用决定；原始产物由引用保留，不复制报告；
   - 满足当前验收条件的最简单设计与关键取舍；按[核心模型与变化边界](../sdlc/references/lifecycles/software-delivery.md#核心模型与变化边界)检查已确认的操作、例子与已有实现并判断适用性，适用时在现有设计与验收关联中记录真实变体、核心契约、扩展方式和代表性验证；不适用时简述理由；
   - 按[模块职责与依赖设计](../sdlc/references/lifecycles/software-delivery.md#模块职责与依赖设计)核对受影响的调用链，在现有设计与验收关联中记录适用的职责、依赖方向、接口与装配取舍及检查方式。
   - 适用项目级架构约束时，按[项目级架构约束](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)把适用条目、确认来源和检查方式接入现有“验收条件 → 设计/契约 → Task → 计划验证”关联；存量缺规范的按当前改动涉及的模块边界以候选交主 Agent，由负责人确认具体内容与范围，未决只暂停依赖工作；
   - 建立一处“当前验收条件 → 设计/契约 → Task → 计划验证”的紧凑关联；规则、schema、接口和验收条件保留各自唯一权威定义，其他位置引用而不复述。新 Feature 可先写计划 Task，`add-task` 后改用实际 Task ID；
   - 按[最早真实增量协议](../sdlc/references/stage-agent-protocol.md#earliest-real-increment)，在既有的“实施计划”阶段或
     “工程任务”用户故事条目中，用简短说明点名最早可检验结果、对应 Task（未登记时为计划 Task）及检查或复现方式；
   - 优先从实际入口走通最小核心用户旅程，写清可观察的业务结果，只把它实际依赖的工作排在前面。需要安装或独立加载时，把同版产物的实际入口纳入该旅程。在已有授权和预算内及早验证必需的外部依赖；
   - 没有用户界面的内部能力使用可复现实验、CLI 或契约结果；若没有独立增量，记录实际依赖原因。不要为此新增章节、字段或表格；
   - API、数据或兼容性变化；
   - Task、依赖和完成条件；
   - 每条验收条件的验收归属：Agent 能可靠自验证的写明可复现的判据和检查入口；确需真人
     判断的写明真人义务、观察者、前提条件和交接位置。客观 UI 判据可由实际运行或可靠检查
     证明，不因面向用户就默认要求试用。缺环境或缺可信证据按验证缺口记录，不改判为真人
     义务。简单条件可引用已有判据，不重复定义；
   - 测试策略、风险与回滚方式。明确主流程、按影响选择的必要反例和受支持变体，以及项目要求在最终候选上运行的完整回归。
     持久化或文件写入按实际格式和边界优先规划风险：文本编码才检查严格 UTF-8 和孤立 surrogate，JSON 解码才检查损坏或过深输入，文件写入才检查路径别名及原文件/临时文件在写入失败后的保护。覆盖率的适用阶段、范围和阈值沿用[覆盖率规则](../sdlc/references/validate-modes/correctness.md#5-覆盖率阈值)。
   - 发布后观察：引用产品结果观察计划；技术发布准备、实际发布/观测结果、反馈证据和缺口。产品指标、基线、目标、观察窗口、负责人和
     Requirement 回流路径只在产品上下文中维护。

   涉及 Web 或 App 用户旅程时，测试策略遵循 [Web 验证约束](../sdlc/references/validate-modes/e2e.md#web) 或
   [App 验证约束](../sdlc/references/validate-modes/e2e.md#app)，将缺失的测试、环境及产物归档准备纳入有界 Task。

   派工、催补、调试和重跑日志不追加到当前有效方案；最终验证和验收证据使用现有独立章节或引用。
   复杂交互和边界按[图示辅助对齐](../sdlc/references/lifecycles/software-delivery.md#图示辅助对齐)表达并核对场景，
   图与正文共同属于当前有效方案。
5. 在 orchestrated mode 请求 `start-feature --engineering-context-ref .sdlc-v1/context/<feature-id>.engineering.md`；
   只有独立、不在主 Agent 编排中的 standalone mode 才直接执行 CLI，写入 Requirement、Feature、分支和上下文引用。
6. 按可独立验证的增量请求 `add-task`；依赖使用 Task ID 明确表示。

## 规划阶段验收

在请求 `start-feature`、`add-task` 前，主 Agent 检查当前有效方案：

- 只把有明确确认或可访问已确认来源的当前产品决定与验收条件视为绑定要求；假设、推断和开放替代项保持分离。
- 实质取舍能解释更简单的路径为何可行或不足、什么信号需要重评。决定可行性的前提有适用证据，或已按[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)安排在依赖实现之前核验。
- 每条当前验收条件都有适当的设计或契约、计划 Task（已登记时为实际 Task ID）和计划验证关联；这不在 `start-feature` 或 `add-task` 前要求已有 Task，也不改变既有创建顺序；简单需求不必为此添加 ID 或表格。
- 每条当前验收条件都写明验收归属：Agent 能可靠自验证的有可复现判据，确需真人的有明确义务、观察者和前提。不把可自验证项写成待用户试用，也不把缺环境的项写成真人义务。判定按
  [阶段协议的按需人工验收与验证历史](../sdlc/references/stage-agent-protocol.md#按需人工验收与验证历史)。
- 既有的实施阶段或用户故事条目明确点名最早可检验结果、对应 Task 和检查或复现方式，或记录无独立增量的实际依赖原因；不要仅从 Task 排序推断该结果。
- 设计、Task、兼容性处理和计划验证没有遗漏、矛盾或未经授权的 scope expansion；适用的核心模型与变化边界有可执行的设计及代表性验证关联，架构说明或实现顺序仍在同一个当前有效方案内。
- 适用的模块职责与依赖决定有代表性调用链作为依据，并关联到 Task 和计划验证。新增抽象能说明当前的使用场景或所满足的工程约束。
- 适用项目级架构约束的条目关联了确认来源与检查方式；未经确认的约束保持候选并标明影响范围，与产品要求或既有规范的冲突已列明 claim 与来源，未决冲突只暂停依赖它的工作。
- 零会话上下文的执行者能从本次 brief、可访问的权威上下文和仓库执行本 Task；必要引用在实际执行 worktree 可读。当前摘录由规划者自己核对，路径、符号、范例和决定来源准确，不用旧报告代替现状。
- 规划基线能定位实际输入；每个 Task 的范围、相关依赖、完成检查与期望结果、特有停止条件明确。自动检查之外仍需人工、视觉或真实使用判断时，写明可观察判据、证据和确认责任，不伪造成命令成功即可通过。
- 对风险或尚存歧义确需独立读计划时，按阶段协议派发新上下文的有界只读分析；仅作候选输入，由主 Agent 接受。运行时不能创建独立上下文时披露限制，不以自读冒充独立评审，不为每个小改动固定新增一次评审。
- 小项目的简短正文仍语义完整且无重复；同类 greenfield 示例的产品 3–5 KB、工程 5–8 KB只作诊断，不是验收上限。超出时说明新增契约或风险，绝不以裁字、省略检查或承诺速度处理。
- 若验证后修改了产品/工程上下文的语义，按[context-prose-and-evidence-applicability](../sdlc/references/stage-agent-protocol.md#context-prose-and-evidence-applicability)
  重新判断证据能否覆盖当前要求，而不将未变的业务 commit 视为自动结论。

新建或实质更新的工程上下文使用 [ENGINEERING.md](../sdlc/references/templates/ENGINEERING.md)：设计固定核心、条件可选设计、
详细实施计划和详细 Task 按源模板顺序共同构成同一个当前有效方案。最早可检验结果仍写在这些既有阶段或用户故事条目中；简单改动可简写适用内容，不要求迁移历史上下文，也不取代当前有效方案。紧凑填写方式见
[小项目上下文示例](../../examples/small-project-context.md)，但不改变模板核心、验收或验证要求。

## Task 质量

每个 Task 应有明确标题、代码范围、完成条件和验证方式；代码范围列出允许修改的实际路径和明确禁止改变的相关契约，足以判断完整 diff 是否越界。必要的现状、仓库范式和共享决定保留唯一权威定义，Task 用精确引用关联；引用不可访问时，仅内联完成该 Task 必需的短摘录，不复制整份产品、工程上下文或先前对话。

步骤明确到文件与符号，按可独立验证单元给出检查和期望结果；不要求每条编辑指令都单跑完整套件。可自动化完成条件写“实际命令 → 期望退出码及关键输出/行为”，不以“正常工作”代替判据；不能自动化的必要条件写明观察方式和证据。尚未运行的命令或尚待建立的验证能力明确标记，不能算已有通过证据。

按独立可交付价值和共享写入边界选择 Task：紧密相关的子命令可在同一纵向 Task 中，不要机械地一个子命令一个 Task。小改动可以只有一个 Task；不要为追求形式拆出无独立价值的步骤，也不要为未明确要求的未来场景设计抽象或扩展点。测试和维护注意按真实风险填写；不为低影响修改制造无意义测试或固定篇幅。

计划细节与派工单位的关系遵循[交付单位与验收范围](../sdlc/references/stage-agent-protocol.md#dispatch-unit-and-acceptance-scope)。
在既有 Task 条目中给出可观察交付物和交回条件；实现步骤无需分别成为派单。首版环境、验证边界和后续增量写入当前有效方案，不能只留在临时交接消息中。

## 完成输出

返回 Feature ID、分支、复用决定、研发上下文路径、Task 顺序、测试命令和第一个可开始的 Task。下一阶段是 `sdlc-build`。
