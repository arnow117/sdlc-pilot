---
name: sdlc-software-delivery
description: >
  软件交付生命周期。把 ready Requirement 转成研发上下文、Feature 和 Task，使用 SDD/TDD 完成实现，
  并把验证、评审和发布绑定到明确的 Git commit。
---

# sdlc-software-delivery

如需创建或更新 `.sdlc-v1` 正文或检查点，先按[生命周期正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)取得独占写权并对每个目标通过根 `check-write --path <相对根的目标>`；纯只读查询与审计无需此检查。

本技能回答“如何可靠地实现、验证和发布产品意图”。按[阶段阅读索引](../sdlc/references/stage-agent-protocol.md#reading-map)选读
[`lifecycles/software-delivery.md`](../sdlc/references/lifecycles/software-delivery.md)。以 §0 为基础，规划读 §1、§5，设计风险按需展开 §2–4。实现读 §6，有取舍或依赖时回看[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)。调试、验证、评审和发布分别在用到时读 §7–10。
涉及用户可见操作时，各阶段还必须加载其中的
[`Global usage-document, story, and parameter contract`](../sdlc/references/lifecycles/software-delivery.md#11-global-usage-document-story-and-parameter-contract)。
规划、实现与评审还按当前阶段加载其中的
[`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)：
建立或复用项目级架构规范、阶段检查与例外/修订的唯一方法在该小节，各阶段入口只在自身触发时加载它，本技能不复制其规则。
开发与自测入口按各阶段加载[克隆后迭代与自测](../sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)。

## Orchestrated mode

各阶段按 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md) 依次执行：主 Agent 拥有状态，
阶段 Agent 返回 artifact、证据、上下文候选和有序 transition 请求。无子 Agent 能力时按相同顺序串行 inline 执行。
合格小项目的 Backlog、Spec、Plan 准备派工及其逐块接受均按协议执行并使用原 CLI。Build 的完整 Task、独立 Validate
与 Review 的职责沿用同一协议；各阶段统一按[运行时选择](../sdlc/references/stage-agent-protocol.md#runtime-selection)加载原生或 T3 Code 适配，不另设派工流程。

## 输入

从本入口开始规划时，先按 [Plan 的输入](../sdlc-plan/SKILL.md#输入)核对所需材料，包括接手存量项目时的定向查找。下列材料也供后续阶段使用。

- ready Requirement 与 `product_context_ref`。
- `.sdlc-v1/project.md`。
- Feature 的 `engineering_context_ref`，若尚无则创建。
- 当前代码、测试和 Git 状态。

## 研发上下文结构

```text
关联 Requirement 与验收条件
长期方向来源与本 Feature 的预期结果
现状代码和约束
复用评估与决定（方法和触发条件由 `sdlc-plan` 定义）
设计与关键取舍
接口、数据和兼容性影响
Task 与依赖
测试和验证策略
风险、回滚与运维要求
实现过程中的工程决策
验证、评审和发布摘要
产品结果观察计划引用；技术发布准备、实际发布/观测结果、反馈证据与缺口
```

## 默认序列

```text
start-feature → add-task → set-task-status
→ record-validation → record-review → record-release
```

1. 规划：按 [Plan 流程](../sdlc-plan/SKILL.md#流程)规划，在复用评估中处理[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)，把产品验收条件映射到设计和 Task，写入研发上下文，同时标明 usage 入口、故事和参数来源是否受影响。
2. 实现：依赖就绪的 Task 才开始；前置关系是传递的，整条路径上的前置 Task 全部完成才可开始。默认先写失败测试，再实现最小改动，并同步受影响的 usage 文档。
3. 调试：用假设和最小实验定位问题，避免无依据地连续改动。
4. 验证：运行与 diff 相符的检查；对于受影响的使用路径，按全局 usage 入口实际操作并记录范围，再把通过结果绑定到当前集成 commit。
5. 评审：根据 surface map 和 diff 加载相关角色；必须修复项清零后批准，并核对使用文档、参数和实际结果一致。
6. 发布：只发布评审对应的 commit；部署与回滚由 `sdlc-ship` 执行，并在工程上下文记录技术发布准备、目标版本的可用条件、
   实际结果、反馈证据和缺口；产品结果观察计划只引用产品上下文。

## 角色与方法

- 客户端、服务端、数据、设计、QA 与安全角色由 [`role-routing.md`](../sdlc/references/role-routing.md) 动态选择。
- 跨两个以上 surface、改变公共接口或数据归属时加载 `architect`。
- 只有高风险持久化格式、跨机器协议、不可逆外部行为或公共 API 兼容性决策，才使用对抗性架构复核。

## Commit 一致性

全部 Task 完成后才能记录通过验证。验证时 `.sdlc-v1/**` 之外的业务代码工作树必须干净；命令保存测试时的 HEAD 作为 validation commit。之后可以提交仅修改 `.sdlc-v1/**` 的状态、上下文和证据。评审与发布要求 validation commit 到当前 HEAD 在该目录之外无差异，且业务代码工作树干净。Task 重新打开或业务代码变化后，重新验证。

上游重开或依赖调整会把受影响的已完成下游退回 `todo` 待复核；这些 Task 重新确认之前，Feature 不算完成。
仍适用的成果可以按当前证据重新确认后沿用，不必重复实现。

工程侧发现产品规则缺口时，停止相关 Task，将问题写回产品上下文，由产品侧决定补充规则、增加 Task 或建立新 Requirement。
