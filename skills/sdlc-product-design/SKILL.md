---
name: sdlc-product-design
description: >
  产品设计生命周期。用 BDD、领域建模、体验设计和质量属性把原始请求收敛为可验证的产品上下文，
  并通过 lightweight state 管理 Requirement 进度。
distilled-from: [Zts0hg/codexspec]
---

# sdlc-product-design

如需创建或更新 `.sdlc-v1` 正文或检查点，先按[生命周期正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)取得独占写权并对每个目标通过根 `check-write --path <相对根的目标>`；纯只读查询与审计无需此检查。

本技能回答“为什么做、给谁做、系统对外表现什么行为”。按[阶段阅读索引](../sdlc/references/stage-agent-protocol.md#reading-map)选读
[`lifecycles/product-design.md`](../sdlc/references/lifecycles/product-design.md)。场景或选择开放时读 §1，确认和修订读 §6–7。已确认的局部修正直接核对受影响的范围与验收。展开具体规格时再取 §2–5 的相关方法。

## Orchestrated mode

遵循 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md)。产品设计 Agent 更新产品正文并请求
必要的 Requirement transition；仅在 brief 明确允许时，可在项目约定目录创建或更新有界原型产物。主 Agent 验证后更新
state。缺少会改变范围的产品决定时返回问题，不猜测推进。准备批次只在协议资格成立时返回本阶段的候选块；未确认决定或
原型反馈仍保留在产品边界。

编排模式下，原型适用性判断及需要创建或更新时的有界写权由主 Agent 在 brief 中给出；发现新事实会改变判断，或所需写权
缺失时，按包内适配反馈主 Agent，不静默跳过或扩大写域。standalone 直接调用时，由本阶段按下方工作顺序自行完成召回与判断。

## 输入

- 原始用户请求或现有 Requirement。
- `.sdlc-v1/project.md` 中与产品边界有关的事实。
- `project.md` 列出的、当前 commit 已验证的长期目标/产品文档；缺失时记录 `none`，不臆造方向。
- `.sdlc-v1/context/<requirement-id>.product.md`。

若 Requirement 尚不存在，先按[需求捕获](../sdlc-backlog/SKILL.md#捕获需求)建立捕获稿，再按当前模式请求或执行 `capture-requirement` 并保存 `product_context_ref`。

## 产品上下文结构

产品上下文按 [PRODUCT.md](../sdlc/references/templates/PRODUCT.md) 保留 requirements 与详细 spec 的源章节顺序、必填标记和条件可选标记。
简单需求可以简写适用内容；条件可选部分仅在适用时出现，核心部分不改成另一种文档结构。产品结果观察计划应写明发布后观察窗口、负责人和反馈回流。

稳定 ID 可以用于复杂需求：`SCN-*` 表示场景，`TERM-*` 表示术语，`RULE-*` 表示规则，`NFR-*` 表示质量要求。简单需求不必为了格式制造大量 ID。
产品决策的来源、变更和未确认事项按[产品决策来源与变更](../sdlc/references/lifecycles/product-design.md#7-产品决策来源与变更)
记录。历史上下文不要求批量迁移，也不另建进度来源。

## 工作顺序

1. 原型召回与选择：开始展开产品上下文前，先读包内 [`sdlc-prototype`](../sdlc-prototype/SKILL.md) 的技能入口和
   [sdlc-prototype 包内适配](../sdlc/references/integrations/product-prototype.md)，按其唯一选择策略得出使用原型方法、
   复用已确认足够的基线、说明依据后跳过三者之一，并把判断与依据写回既有产品上下文或当前 brief。召回不依赖用户点名
   该技能，也不推迟到设计结束后；不要求所有需求都产出 HTML。编排模式下沿用 brief 已给出的判断与写权范围。
2. 方向对齐：读取已验证的长期目标/产品来源，只引用与本 Requirement 有关的约束；没有来源时明确记录缺口。涉及界面取舍时，方案形成前按[项目设计方法](../sdlc/references/roles/design.md#项目设计方法)核对已有决定与偏好。
3. 问题发现：确认用户痛点、现状、结果和不做什么。在现有需求陈述中写明本期向谁交付什么、由谁负责到哪一步。接收者与最终使用者不同时，说明各自要完成的事。已有交付约定可直接引用，仅补本期变化。按[尽早处理实质产品选择](../sdlc/references/lifecycles/product-design.md#尽早处理实质产品选择)和
   [阶段协议的判断边界](../sdlc/references/stage-agent-protocol.md#judgment-boundary)处理需由人决定的事项，包括尚无确认来源或
   明确委托的实质主观视觉方向。可先展示候选，依赖选择的验收待确认。需要外部事实时按[调研上下文](../sdlc/references/research-context.md)
   记录决策问题、来源和证据范围；已确认来源、明确委托的选择和普通低风险默认值不重复询问。
   在展开详细规格前执行[产品探索与收敛](../sdlc/references/lifecycles/product-design.md#产品探索与收敛)，按反馈选择下一步。需要借原型做决定时，在这一步就使用第 1 步选定的方法。
4. 行为设计：用 Given/When/Then 和例子覆盖主路径、失败路径、权限与边界。需求迭代时按[让自检随需求迭代](../sdlc/references/lifecycles/software-delivery.md#让自检随需求迭代)主动核对已有项目自检的影响。
5. 领域澄清：建立统一语言，识别实体、值、规则、不变量和归属边界。
6. 体验设计：明确状态、反馈、空态、错误、无障碍和跨端差异。涉及页面、组件、表单、导航、空态、loading/error
   反馈、响应式、无障碍或视觉方向时，即使没有代码 diff 也选择 `design`；按
   [`design` 角色卡](../sdlc/references/roles/design.md) 和其引用的可选适配复用既有事实，只补会改变体验或验收的缺口。
   把所选方法中已采纳的交互规则落到具体场景，待确认的建议单列在现有产品上下文中。后续制作原型复用这些决定。
   按第 1 步的判断结果处理原型；需要制作候选时，展示可打开的版本与定向反馈动作，并把确认、委托或开放项和版本影响写回
   产品上下文。它不替代产品上下文、当前阶段或生产验证。
7. 质量设计：明确性能、可靠性、安全、隐私、可观测和评估要求，以及可在发布后观察的结果信号。
8. 产品确认：按[产品决策来源与变更](../sdlc/references/lifecycles/product-design.md#7-产品决策来源与变更)
   区分已确认的当前决定、假设和开放替代项；再检查方向来源、场景、规则、验收条件和结果指标无矛盾，处理未决问题。

## 角色

- 默认加载 `product-owner`。
- 术语、规则或业务边界复杂时加载 `domain-expert`。
- 交互或视觉行为显著时加载 `design`；没有代码 diff 不影响该选择。
- 涉及敏感数据、认证、授权、支付或合规时加载 `security`。

## 状态

产品侧只执行 `capture-requirement` 和 `mark-requirement-ready`。它可以用 `product-projection` 查看研发进度，但不修改 Feature、Task、验证、评审或发布状态。

产品规则发生实质变化时，先更新产品上下文；已经发布的能力通常新建 Requirement，不改写已完成记录。

## 可选方法

- 需要逐轮澄清一个含糊的需求时，使用[苏格拉底式提问](references/prompts/socratic.txt)。
- 需要从目标和硬约束重审已有方案时，使用[第一性原理](references/prompts/first-principles.txt)。
- 需要从其他领域寻找可迁移的解法时，使用[跨领域借解](references/prompts/cross-domain.txt)。

- 其余原文由[产品探索与收敛](../sdlc/references/lifecycles/product-design.md#产品探索与收敛)按问题选用，包括多路径探索、双向钢人论证、最小实验、反向拆解与事实核查。

模板来源为卡兹克的[12 个常用 Prompt](https://mp.weixin.qq.com/s/NAdhdFrUq9-BKelqzqpwBQ)。
