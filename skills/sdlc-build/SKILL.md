---
name: sdlc-build
description: >
  实现阶段。按 Feature 的研发上下文和 Task 依赖推进代码，默认使用 TDD，
  记录必要的工程决策并通过 lifecycle_state 更新 Task 状态。
---

# sdlc-build — 实现 Feature

如需创建或更新 `.sdlc-v1` 正文或检查点，先按[生命周期正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)取得独占写权并对每个目标通过根 `check-write --path <相对根的目标>`；纯只读查询与审计无需此检查。

## Orchestrated mode

遵循 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md)。build Agent 可以修改本 Task 的代码和
工程上下文，但不更新 lifecycle state；它返回 `set-task-status` 请求和命令证据。Feature 特有发现留在工程上下文，
产品行为更新产品上下文。只有入口、命令、配置、环境、资源、surface 或长期来源等稳定项目事实实际变化时，才返回
`project_candidates`；否则返回 `[]`。明确跨项目的 SDLC 通用改进才提议 evolve。
用户交流、原授权内连续推进和增量展示的边界由该协议唯一规定；本阶段只在下述实现循环提供真实增量的报告入口。

## 入口

先看结果是否依赖其他接口的行为。若正确性、权限或恢复依赖接口没有明说的保证，先读[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)，核实前提再决定能交付什么。代码短也不能省去这一步。

仅修正已确认的局部内容，已有材料足以核对改动与不变项且无需项目操作时，直接交付改动和具体检查，不另查方法文档。项目 Task 的必读输入、写入前核对和必做检查不变。可按链接锚点合并读取当前所需小节。

1. 从唯一正式集成根读取 `feature-projection --feature-id <feature-id>`。授权的隔离 Task 可使用主 Agent 从正式根核实的现行交接，不依赖任务副本中的 state。
2. 读取 `engineering_context_ref` 与 `product_context_ref`，或使用该交接中可核实的当前必要只读摘录。来源、身份或内容缺失不明时暂停并交主 Agent 核实，恢复时从正式根重核。按 [`sdlc-software-delivery` 入口](../sdlc-software-delivery/SKILL.md)选读实现方法，沿用已确认的计划和验证范围，不重走规划。
3. 核对登记 branch、实际 worktree 根目录、当前显式本地 branch 与完整 HEAD。分支用途或身份不明时暂停相应写入，交主 Agent 核实，不自行 checkout 或编辑 state。
   - 并行资格满足且 brief 明确授权[隔离 Task 分支](../sdlc/references/collaboration-discipline.md#54-多-agent-task-分支协议)时，分别核对 Feature 登记的集成分支与任务的 worktree、分支、已接受的集成基线和写入范围。全部匹配才可执行，保留原 Feature 登记。任务分支不另写进度。
   - 确实要移动整个 Feature 的开发位置时，由主 Agent 按[开发分支登记迁移](../sdlc/references/lightweight-runtime.md#51-开发分支登记迁移)完成同 Feature 写入者交接、迁移审计与受控修正后，用实际 worktree 重新发送完整 brief。混合布局按该节使用既有外部交接证据。
4. 对当前流程中新规划的非简单 Feature，确认研发上下文已经记录复用评估及决定；若缺失，或实现前发现候选框架、依赖能力与原评估明显不符，返回 `sdlc-plan` 更新设计，不在 build 阶段临时拍板引入框架。
5. 读取 [`Global usage-document, story, and parameter contract`](../sdlc/references/lifecycles/software-delivery.md#11-global-usage-document-story-and-parameter-contract)；若本 Task 影响用户可见操作，同步更新唯一 usage 入口及其详细参数/操作链接。
6. 选择一个依赖已完成的 Task；前置关系是传递的，整条路径上的前置 Task 全部 `done` 才能开始。不要同时修改多个相互覆盖的 Task。首次写入前：
   - 按[规划基线与 STOP conditions](../sdlc/references/stage-agent-protocol.md#规划基线与-stop-conditions)复核本 Task 的规划基线、实际输入与依赖交付结果。
   - 按 [`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)核对本 Task 适用条目及确认来源；发现偏离、缺口或候选约束时报告主 Agent，不在 Build 内定稿长期正文。
   - 主 Agent 的派工前检查不替代此时的核对；普通已接受依赖变化按协议判断适用性，不自行更新 SHA、扩大范围或把差异视为已获授权的重规划。
   - 上游被重开后，本 Task 及其下游会退回 `todo` 待复核。仍有效的成果可以按当前证据重新确认后沿用，不默认作废也不默认信任旧证据；需要改依赖时按[调整任务依赖与下游复核](../sdlc/references/lightweight-runtime.md#调整任务依赖与下游复核)由主 Agent 预览并应用。
7. 根据 `.sdlc-v1/project.md` 和 Git diff 加载相关角色卡与语言参考。
   按[克隆后迭代与自测](../sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)落实本 Task 涉及的开发入口及命令，核对受影响的已有项目技能，并报告需要局部刷新的 `project_candidates`。
   准备检查资源前，若会留下临时隔离或 mock 环境、测试数据，或会启动服务、浏览器、模拟器、容器、VM 或明显占用主机资源（包括大型磁盘资产），按唯一的
   [验证资源生命周期](../sdlc/references/stage-agent-protocol.md#verification-resource-lifecycle)处理。
   涉及 Web 或 App 用户旅程时，按 [Web 验证约束](../sdlc/references/validate-modes/e2e.md#web) 或
   [App 验证约束](../sdlc/references/validate-modes/e2e.md#app) 落实当前有效方案中的测试资产、环境与产物归档准备，
   供 Validate 独立执行；只有实际入口或资产位置因此改变时，才作为 `project_candidates` 返回，由主 Agent 核对后更新
   `project.md`。代码修复、测试数、覆盖率、候选 commit 或 HEAD 变化本身返回 `[]`。

## 实现循环

按[交付单位与验收范围](../sdlc/references/stage-agent-protocol.md#dispatch-unit-and-acceptance-scope)承接完整工作；
内部实现、测试和普通修正由同一执行者推进，按既定交回条件汇总，而不是每个内部步骤都返回主 Agent 另行派单。

1. 在 orchestrated mode 的结果中请求 `set-task-status ... --status in_progress`；只有独立、不在主 Agent 编排中的
   standalone mode 才直接调用 CLI。
2. 复述本次交付结果、交回条件和对应产品验收条件；承接 Task 内的已规划增量时，保留完整 Task 尚未满足的完成条件。
3. 写明会影响实现或验收的假设；高风险歧义先确认，低风险默认值说明后继续。
   先执行 Task 承接的前置检查。实现中发现新依赖时按入口判断是否需要补验。前提满足判据才继续依赖实现，区分功能尚未实现的预期红灯和前提被证伪。
4. 优先写失败测试，确认失败原因与目标行为一致。
   因需求变更调整旧测试的输入或前置条件时，保留仍有效的检查，同时在交付的回归测试中保留原输入，按新规则断言并验证结果。保留影响行为的初始状态和操作顺序，区分显式传参和省略参数。若新规则要求拒绝原输入，就验证拒绝结果。可拆分用例或复用已运行的等效测试，须核实实际触发条件和结果断言。无法在授权范围内安全验证时，交回证据缺口。
   改写或替换旧测试时，对照原断言能检出的错误。对仍违反现行契约的情况，逐项核实交付套件仍能检出，发现退化时补强检查或交回缺口。涉及可变数据时，按[验收证据核对](../sdlc/references/stage-agent-protocol.md#验收证据核对)检查期望值是否独立。
   涉及持久化时，按实际格式和边界尽早覆盖风险：
   - 文本编码才检查严格 UTF-8 和孤立 surrogate；
   - JSON 解码才检查损坏或过深输入；
   - 文件写入才检查路径别名及原文件/临时文件在写入或替换失败后的保护。
5. 实现满足当前完成条件的最小改动。优先从真实入口跑通 Plan 选定的主流程及其必要保护，补齐按风险选定的边界和已支持变体。需要安装或独立加载时，尽早用同版候选验证该入口。新增扩展点须有当前需求或已确认的工程约束作为依据。
   用实际差异复核[变更影响范围](../sdlc/references/lifecycles/software-delivery.md#按变更判断约束的影响范围)。发现计划遗漏的使用者或间接影响时，交回路径、证据和影响，越出授权范围前由主 Agent 处理。
   跨端检查用真实生产方生成样本，经真实消费入口核对结果。按风险保留可重放的时序和关键观察，说明替身覆盖的边界。
   验证迟到、重复或冲突回执时，在消费入口按项目已有的关联方式区分真实与人工注入的事件。按契约断言真实回执的到达顺序、处理结果和副作用。若另有人工注入，分别取证，确保缺少必要的真实回执时检查会失败。合计次数不能证明来源。
   邀请用户排障或试用前，先在现有授权内完成能自主执行的真实入口检查。保留同版首开与刷新或重试的差异，首开失败先定位。按[证据适用性](../sdlc/references/stage-agent-protocol.md#5-evidence-git-and-mandatory-stop)重验候选变化影响的入口。仅提交号变化不自动重验。确需真人判断或额外授权时，说明已验证的范围和需要用户完成的具体操作。稳定增量仍可按第 8 步提前展示。
6. 按阶段协议[证据适用性](../sdlc/references/stage-agent-protocol.md#5-evidence-git-and-mandatory-stop)运行受影响区域的静态检查和测试，以及项目要求的累计检查；保留有意义的测试先行和回归，不以局部通过替代仍适用的项目要求。
   首次建立或实质修改关键检查、发现漏判或依据冲突时，用已知错误样本确认它会因预期原因失败，涉及数据保留时按[反例核验](../sdlc/references/validate-modes/correctness.md#4-本轮实际运行)选择样本。可复用等价的失败记录。
7. 必要时重构，再运行相同检查；只修改本 Task 范围内的代码，不顺带格式化、重构或清理无关区域，只删除本次改动产生的无用代码。
8. 若已经有稳定、证据支持且可查看的阶段增量，按[最早真实增量协议](../sdlc/references/stage-agent-protocol.md#earliest-real-increment)
   通过宿主已有消息能力做中途汇报：
   - 汇报内容：入口或产物引用、实际命令和验证范围、被测版本和工作区事实及已知缺口；首个真实增量可以早于覆盖率汇总、格式化或提交收尾，但不能跳过该增量实际依赖的数据保护。
   - 边界：不结束阶段、不重派 Task、不新增结果字段或进度记录，也不把未完成 Task 标为 `done`；汇报后继续当前已授权执行。
   - 降级：宿主不能中途发送消息时，仅将同一报告延后到最近可响应点；执行者和降级条件仍唯一遵循该协议，不强制新消息工具。
9. 把有长期价值的本 Feature 设计决定、代码位置变化和风险更新到研发上下文：
   - 需要成为项目级架构约束时，按[项目级架构约束](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)的有界维护与确认流程交主 Agent 指派正文写者，Build 身份不自带长期正文维护权；实质变更涉及适用条目时核对并记录适用性、检查证据与偏离，不静默扩大例外范围。
   - 涉及已有图示时遵循[图示辅助对齐](../sdlc/references/lifecycles/software-delivery.md#图示辅助对齐)的同步约定。
10. 逐条核对 Task 的完成条件及其对应验收条件，记录实际检查命令和结果：
    - 声称“已有测试覆盖”或建议启用前，按[验收证据核对](../sdlc/references/stage-agent-protocol.md#验收证据核对)给出实际触发、观察和会检出错误的断言或判据。第 6 步适用的反例逐项注明实测或复用依据，标明未核实项及原因。当前 Task 必需的证据欠缺时，在范围内补验或交回缺口。补齐前不请求 `done`，也不建议启用。
    - Task 自身的完成条件已满足，而当前有效方案把必要真人观察或独立验证明确留给 Validate 时，记录实际候选、待验条件与责任人并交接 Validate；无需在 Build 冒充这项观察已通过。
    - 若真人决定或观察本身就是该 Task 的明确完成前提，则仍须先满足该前提。
    - 满足 Task 完成条件后在 orchestrated mode 请求 `set-task-status ... --status done`，只有独立、不在主 Agent 编排中的 standalone mode 才直接调用 CLI。

## 调试

遇到意外失败时，先形成可证伪假设，再做最小实验。不要连续堆叠无依据的修补。若发现产品规则缺口，停止当前 Task，将问题写回产品上下文并交给产品侧确认。

修复后按原触发条件和原入口回归，必要离线自测由原实现者完成。报告已解释的原因、实际检查结果、尚未解释的现象及下一步，不以其他入口或重试结果代替。

命中 Task 特有停止条件时，使用阶段协议已有结果和证据字段返回实际观察、影响及所需决定/证据；不降低完成判据或绕过必要检查。范围内且不改变契约的普通适配可继续，完成输出说明其理由、影响和验证；实质方案变化交主 Agent 协调当前有效方案与完整 `supersedes`。非收敛判定、历史与诊断额度仅按协议 §5，不另以命令失败次数计数。

## 并行

主 Agent 首次派工、收到交回、集成完成或出现影响执行条件的新事实时，按[就绪任务重评](../sdlc/references/stage-agent-protocol.md#reassess-ready-tasks)安排可启动的工作。执行者发现新前置或前提失效时，在宿主允许的反馈点交回调用路径、证据、影响和恢复条件，保留未交付改动。

并行资格、分支/worktree 隔离和集成验收由
[`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md#3-planning-implementation-integration-and-review)
唯一确定。本阶段只在主 Agent 已作出该判断后执行授权的一个 Task；否则串行。

## 完成输出

返回已完成 Task、变更摘要、测试结果、尚未完成或被阻塞的 Task。按 [§6 实现](../sdlc/references/lifecycles/software-delivery.md#6-实现tdd)处理局部修正，用一句话交代具体检查和结果，不能运行就写明未运行和可直接核对的预期。涉及选型时简述重评信号，暂停时说清恢复条件。若存在可查看的真实增量，附上上述入口和证据事实。主 Agent 核对活动任务已完成后，按 `next` 进入验证。

上游重开或依赖调整后被退回 `todo` 的 Task，在主 Agent 重新确认前不算完成；交付前核对 `feature-projection`
的 `dependency_review` 没有遗留的不一致。
