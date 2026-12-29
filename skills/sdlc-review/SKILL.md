---
name: sdlc-review
description: >
  评审阶段。根据已验证 commit 的 diff 动态加载产品、架构、客户端、服务端、数据、设计、
  质量与安全角色，检查重复实现与可避免工程债，合并发现并记录评审决定。
distilled-from: [DietrichGebert/ponytail, Zts0hg/codexspec]
updated: 2026-09-05
---

# sdlc-review — 多角色代码评审

如需创建或更新 `.sdlc-v1` 正文或检查点，先按[生命周期正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)取得独占写权并对每个目标通过根 `check-write --path <相对根的目标>`；纯只读查询与审计无需此检查。

> CodexSpec 的评审输入与范围方法改编自其固定版本
> [change-review.md](https://github.com/Zts0hg/codexspec/blob/d76d358a9f79a9b131bb2eccb85670e5d81b7dca/templates/review-code/change-review.md)。

## Orchestrated mode

遵循 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md)。运行时支持时，主 Agent 使用与实现者不同的
新 review Agent；否则按相同检查串行完成并披露 fallback。review Agent 不修改实现或 state，只返回发现、证据和
`record-review` 请求，由主 Agent 验证后执行。角色映射与不可用 fallback 按协议的
[运行时选择](../sdlc/references/stage-agent-protocol.md#runtime-selection)读取所选适配；更换传输方式或专业角色卡不替代独立性与模型要求。

涉及并行 Task 时，核对[集成与恢复契约](../sdlc/references/collaboration-discipline.md#54-多-agent-task-分支协议)及其证据，按当前有效方案检查覆盖与缺口。

对影响交付的依赖判断，沿实际调用路径查漏掉的前置、被当作硬依赖的假设或资源互斥、为绕开核心问题而删除的约束，以及变更后仍引用的旧证据。用反例说明影响；有明确串行要求或隔离条件不足时，串行本身不是缺陷。

## Review input and scope

主 Agent 给独立 review Agent（或串行 fallback）提供已确认的产品 artifact、当前有效方案中的实际设计理由和适用契约、
validation commit/diff，以及选定的原始环境、配置和变更事实。它同时列出中性的未完成验证义务或已知证据缺口，并引用现有
Validation/证据位置。

不提供实现对话中的推理过程、早先的正确性结论，或“修复已经成功”的声明来预设结论。评审者自己依据当前 artifact 和原始事实
判断；运行时 fallback 不改变这项输入纪律，也不能称为独立评审。

首次评审以基线到 validation commit 的累计 diff 为范围。返修后的重新评审优先检查上次已评审版本以来的 delta、
未解决发现及受影响契约和调用链，同时保留必要的累计一致性检查。区分原有缺陷、本次引入缺陷和被本次变化新触发或放大的
原有缺陷；已解决发现仅在出现新的回归证据时重新打开，不能仅重复先前断言。轮内发现去重和有界根因搜索仍按本文件执行，
意见处理沿用 receiving-feedback。

涉及多客户端或多仓契约时，提供评审所必需且可访问的依赖路径、相关 revision/API 版本和原始源事实；区分观察事实与推断，
列出缺失上下文及其对结论的限制，不要求扫描所有仓库。中性输入禁止预设正确性结论，但不排除必要的源事实。

只读评审按 [Validate 的同一风险核对依据](../sdlc-validate/SKILL.md#流程)区分已有证明与必要补验，缺口交回 Validate，不强制固定全套清单。证据适用性遵循[阶段协议 §5](../sdlc/references/stage-agent-protocol.md#5-evidence-git-and-mandatory-stop)。

只读评审记录本次相关契约、调用链和正常失败场景的覆盖情况与实质缺口，并引用现有 Validation 结果或缺口；不重建验收条件、
结果和证据表，也不新增独立评审报告或评分。

选中 [`security-scan`](../sdlc/references/validate-modes/security-scan.md) 时，提供与 validation commit 绑定的原生扫描证据、
实际范围、发现和未解决缺口。review 核对可达性、反证、覆盖及当前处置策略；需要补证据时交回 validate，不默认重复运行同一模型扫描。

## 入口

- Feature 必须已通过验证。
- validation commit 到当前 HEAD 在 `.sdlc-v1/**` 之外不能有差异。
- 当前业务代码工作树必须干净；仅 `.sdlc-v1/**` 可以有待提交的上下文或状态修改。
- 读取项目、产品和研发上下文，但只加载与本次 diff 有关的部分。
- 按[克隆后迭代与自测](../sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)检查受影响的开发入口、命令与证据是否一致，核对实际改动的授权范围。
- 涉及[技术取舍与关键假设](../sdlc/references/lifecycles/software-delivery.md#技术取舍与关键假设)时，从实际调用方核对设计和实施层决定的前提与重评信号，包含计划漏写的依赖。仍符合契约的变体能使实现失效时，沿用现有发现及补验流程指出反例或证据缺口。
- 上下文含相关图示时，按[图示辅助对齐](../sdlc/references/lifecycles/software-delivery.md#图示辅助对齐)核对图、正文、实现与已有证据；不以图的数量代替覆盖判断。
- 按[模块职责与依赖设计](../sdlc/references/lifecycles/software-delivery.md#模块职责与依赖设计)核对当前方案、实际调用链和验证证据。发现职责分散、依赖违规或不必要的抽象时，指出实际位置、影响的调用方以及相关规则或行为证据，并沿用现有严重级别与处置方式。
- 按[核心模型与变化边界](../sdlc/references/lifecycles/software-delivery.md#核心模型与变化边界)判断适用性；适用时对照已声明的变化、核心契约、实现及代表性验证证据，检查真实变体是否共享机制、扩展是否符合接口，以及非法输入和既有行为是否得到覆盖。
- 涉及项目级架构约束时，按 [`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)读原始规范、确认范围和实际 diff：违反适用条目用 `violates`，恢复适用权威用 `preserves`，无权威覆盖的新约束需求或权威冲突用 `novel-human`；批准当前交付不能反向批准长期规则，例外与正文修订按该节的有界流程处理。
- 读取 [`sdlc-validate`](../sdlc-validate/SKILL.md#验收条件与证据对应) 对研发上下文验证/证据部分的要求，核对当前有效验收条件的覆盖缺口与实现版本；不复制或重建验收条件/结果/证据表。
- 依照 [context-prose-and-evidence-applicability](../sdlc/references/stage-agent-protocol.md#context-prose-and-evidence-applicability)
  由主 Agent 先判断验证证据是否仍覆盖当前产品决定和当前有效方案；不把未变的业务 commit 当作自动证明。
- 对用户可见改动，读取 [`Global usage-document, story, and parameter contract`](../sdlc/references/lifecycles/software-delivery.md#11-global-usage-document-story-and-parameter-contract)，核对 guide → story → parameter source → actual-use evidence；缺少真实范围不得被测试、截图或 doccheck 掩盖。

可用以下检查确认实现未变化：

```bash
git diff --quiet <validation-commit>..HEAD -- . ':(exclude).sdlc-v1/**'
test -z "$(git status --porcelain --untracked-files=all -- . ':(exclude).sdlc-v1/**')"
```

任一检查失败时回到 build/validate。角色选择和评审 diff 以 validation commit 的业务代码为准，不把后续 `.sdlc-v1/**` 提交当作实现改动。

## 角色选择

调用 [`role-routing.md`](../sdlc/references/role-routing.md) 的解析规则。通常至少加载 QA；跨模块或改变接口/数据边界时加载 architect；敏感数据、认证、授权、支付或供应链变化时加载 security。

当前 review Agent 串行汇总所选角色视角，每个发现包含严重级别、文件与行、问题、影响、建议修复和验证依据。
主 Agent 决定是否在实现之后另派一个实际独立的只读 review Agent；不能派发时只能披露串行 fallback，不称独立评审。

## 发现处置（disposition）

每条发现除保留上述原有字段外，另含一个 `disposition` 字段，回答"本条发现与当前适用权威的关系"，值为下表原词之一；评审记录必须可机器区分五类（使用英文原词）。权威仅指已确认或明确委托、且覆盖该项 claim 的当前要求；候选、历史决定或生成的评审结论不能自行授权新行为。适用权威定位、升级分析和责任人写入既有问题/建议修复/验证依据内容，不另建结果 schema。

| disposition | 判定语义 | 输出及可验证例子 |
|---|---|---|
| `preserves` | 恢复或保持适用的现有权威，仍须正常正确性评审 | 引用权威与符合依据。例如要求非法输入不落盘，diff 补充相应拒绝分支；检查失败前后文件一致。不能据此跳过测试。 |
| `settled` | 已有明确的人类决定覆盖当前争议，无需重新决定 | 引用准确决定及适用范围，继续正常正确性评审。例如当前已决定只读查询，评审再次建议顺手修复 state；引用该决定收束争议。 |
| `violates` | 当前行为与适用权威相矛盾 | 引用冲突要求、具体影响和最小合规修改。例如只读查询写入时间戳；建议移除该写入并验证查询前后 state 字节相同。 |
| `novel-human` | 无现有权威覆盖、需要人决定的新行为，或权威冲突不能由 agent 自定优先级 | 指明应行动的用户/owner、一个具体问题、已完成分析、权威冲突或缺口、可选方案及影响。例如两个已确认协议要求互斥，不能用"更新的文档优先"补猜。可分离的未决变化拆出，其他已授权工作继续。 |
| `out-of-scope` | 归其他 owner 或本次授权范围之外 | 引用本次边界，定位应接收的 owner/后续工作；未知则明示。例如评审 CLI 参数变更时发现无关发布配置问题，仅路由，不借此扩大当前 Task。 |

同一记录只给一个 disposition；若一条发现包含两个独立决定，先拆分为多条发现再分别归类。严重级别与缺陷来源仍按现有规则判断；`preserves`/`settled` 不是"自动通过"，`novel-human`/`out-of-scope` 也不是忽略当前正确性或安全问题的理由。已有决定在出现新的冲突或回归证据时仍可被重新检查，须给新证据，不能仅重复旧断言。

disposition 与本文件既有两个分类维度正交并存、不互相取代：缺陷来源区分（原有/本次引入/新触发放大）分类缺陷起源，[计划与交付核对](#计划与交付核对)检查计划一致性，disposition 分类发现与现有权威的关系；三者并存于同一条发现记录。

非收敛衔接：[阶段协议 §5](../sdlc/references/stage-agent-protocol.md#5-evidence-git-and-mandatory-stop) 触发的停止/升级报告使用 `novel-human` 词汇描述需要的决定，走既有 `incomplete`/`blocked` 与 `unresolved_items`/`context_updates` 载体，不新增状态或结果字段；未定位到 canonical 冲突时明确写"未定位"，不编造冲突点或新的产品决定。

## 计划与交付核对

当前 review Agent 在已有输入范围内执行下列检查，不新增评审报告或结果表：

1. 对照当前有效方案和 Task 完成条件，逐项核对期望结果与适用的独立 Validation 证据。不能以 Build 的“通过”代替独立验证；证据复用、缺口补验和阶段特有检查唯一遵循阶段协议 §5。没有输入变化或缺口时，不机械重跑全部完成命令。
2. 将实际变更路径与允许写入范围及明确禁止改变的契约对照，读取本轮完整相关 diff；不只读 diff stat、摘要或新文件。源码、测试、配置、依赖和文档改动均须能追溯到当前 Task、验收条件或已接受方案；合理但无关的重构、格式化或清理仍按 scope drift 报告。适用项目级架构约束时对照[项目级架构约束](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)的原始正文与确认范围核对实际 diff，偏离按 disposition 如实报告，不以记录理由自动授权。
3. 按问题的实际意图、仓库范式和相关调用链判断是否解决目标。按[验收证据核对](../sdlc/references/stage-agent-protocol.md#验收证据核对)直接读取新增、改动和据以验收的既有测试断言及实测记录。按 [QA](../sdlc/references/roles/qa.md) 检查真实行为、回归与失败路径，避免空断言、只验证 mock 或平凡存在性检查。命令 exit 0 或覆盖率数字本身不能证明目标已覆盖。
   按[变更影响范围](../sdlc/references/lifecycles/software-delivery.md#按变更判断约束的影响范围)核对实际使用者与适用证据。涉及过程承诺时，区分真实争用与串行同终态。
   检查测试筛选、跳过、期望值或容差变化是否掩盖回归。生产方和消费方一起改动时，对照独立规范或已核实样本，防止两端一起改错仍通过联调。
4. 对已记录的范围内适配，按观察事实、当前契约和证据判断，不因偏离最初步骤自动否决。未记录或无法追溯的偏离须澄清；记录理由不自动授权越界或修改产品条件。确需实质变更时先按当前有效方案、完整 `supersedes` 及合法状态规则处理，再完成必要 build → validate → review。

必需证据缺失或实现变化时不批准；返修仍交同一实现者。不可行方案、重复返修与失败历史按阶段协议处理，不新增 verdict、固定返修轮数或清零计数。

此处“完整相关 diff”仍服从已有首次累计、返修 delta 加必要累计检查的规则，不是每次返修从头重审所有无关历史。

## 重复实现与可避免工程债

每次 review 都检查本次 diff 中新增或修改的实现。由当前 review Agent（串行 fallback 时为主 Agent）执行，
与角色发现一起汇总，不新增角色或子流程。可以只读检索相关调用链和候选实现以采集证据；不扩大为全仓清理，
不直接修改实现，不设置删行指标。

| 检查项 | 需要确认的事实 |
|---|---|
| 重复实现 | 仓库已有实现、标准库、平台原生能力或已安装依赖是否已满足当前需求；确认实际版本、调用方式和语义差异后再建议复用。 |
| 抽象不足或不必要 | 当前真实变体是否因缺少共享核心而复制规则；新接口、包装层、工厂或扩展机制是否承担当前需求或明确工程约束中的职责，还是仅服务尚不存在的需求。 |
| 冗余配置与依赖 | 新配置项或依赖是否有当前使用场景，其能力是否可由现有实现或能力满足；删除时是否影响部署或使用方。 |

单实现接口、调用者少、代码行数多，本身都不构成问题。保留有据的职责边界与依赖隔离，以及必要校验、错误处理、
安全与可访问性、版本兼容、幂等与并发控制和必要测试；不能用减少代码量替代需求与工程约束判断。

每项发现沿用现有评审格式，并明确写出：

- **严重级别与位置**：文件与行、问题及实际影响。
- **可删或替换项与证据**：明确具体项；纯删除写“无需替代”，给出相关调用或配置使用情况，以及当前需求不需要该项的依据。替换则引用候选实现的文件与符号，或与当前版本匹配的 API/文档，说明能力与语义为何适用。
- **行为保持依据与验证方式**：说明删除或替换后如何保持当前需求、接口语义及相关兼容、并发和失败处理约束，并指出可复用的测试或必要的验证方式；区分已有验证证据与待验证判断。

证据不足时明确缺口，不直接断言应删除。普通简化归为建议改进；只有违反明确约束或存在可证实影响时，
才按影响列为必须修复，不能让个人风格偏好阻塞发布。没有发现时明确写一句“本次 diff 未发现有证据支持的重复实现或可避免工程债”。

若 finding 显示可重复的根因，围绕本次 diff 的契约、模块或调用链做有界的相关实例搜索，并记录搜索范围、命中或未命中和它对结论的影响。不要把这类搜索扩大为全仓清理；只有有证据的相关实例进入本次评审或后续有界工作。

批量处置评审意见和返修时，遵循共享的 [`receiving-feedback`](../sdlc/references/receiving-feedback.md) 纪律。它是意见的核实、归类和证据记录权威来源；本评审不复制其流程。

有依据的保留或延期决定随评审处理结果写入现有研发上下文，说明理由、适用局限和明确的重访触发条件；
不得借延期绕过阻塞正确性或安全的问题。采纳建议并修改业务代码后，仍按 build → validate → review 重新验证和评审。

## 合并结论

1. 检查问题的位置、触发条件和根因，合并同一问题的重复报告，包括上述检查与各角色的发现。
2. 区分必须修复、建议改进和信息项；检查每项业务代码改动是否能映射到 Task 或验收条件，将无关的重构、格式化或清理作为 scope drift 报告。
3. 把结论与处理结果写入研发上下文。
4. 存在必须修复项时，在 orchestrated mode 请求；只有独立、不在主 Agent 编排中的 standalone mode 才执行：

```bash
lifecycle_state.py --repo <repo> record-review \
  --feature-id <feature-id> --decision changes_requested --by <reviewer>
```

修复后重新验证，再重新评审。

已有 `reviewed` 时，新的实际必须修复项可以先保存在工程评审记录。即使写该记录使 validation 指纹
`stale`，只要 Git 前提满足且具相应评审权限，仍按上述拒绝路径记录：它撤销旧评审和其快照，Release
维持 pending，不清掉 `validation.result=pass` 也不补签其指纹。拒绝路径不从 stale validation 继承
通过，也不等待原验证者上线。CLI 前提不满足或拒绝写入被拒时，保存已确认的阻塞发现并停止该 Feature
后续调度，旧 approved 不可用于发布。详见
[阶段协议的批准型重记、独占与读回](../sdlc/references/stage-agent-protocol.md#批准型重记独占与读回)。

5. 没有未处理的必须修复项且必要证据已核实时，在 orchestrated mode 请求；只有独立、不在主 Agent 编排中的 standalone mode 才执行：

```bash
lifecycle_state.py --repo <repo> record-review \
  --feature-id <feature-id> --decision approved --by <reviewer>
```

评审决定只对应 validation commit。研发上下文和 state 的后续提交不改变该实现版本。通过后进入 `sdlc-ship`。
