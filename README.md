# sdlc-pilot

sdlc-pilot 是一组供 Claude Code 和 Codex 使用的技能。你可以让 Agent 把需求整理成验收标准，按任务实现，在具体的 Git 提交上验证、评审并记录发布结果。进度和设计都保存在项目仓库里，换人或换机器后也能接着做。

## 安装

**Claude Code**　在会话中从插件市场安装：

```text
/plugin marketplace add arnow117/sdlc-pilot
/plugin install sdlc-pilot@sdlc-pilot
```

**Codex**　在终端克隆仓库，将技能链接到本地技能目录，然后打开新的项目会话：

```bash
git clone https://github.com/arnow117/sdlc-pilot.git
cd sdlc-pilot
mkdir -p "$HOME/.agents/skills"
for skill in "$PWD"/skills/*/; do
  ln -sfn "$skill" "$HOME/.agents/skills/$(basename "$skill")"
done
```

## 第一次使用

在**要开发的项目**里打开会话，按你的安装方式输入一条请求。

**Claude Code**

```text
/sdlc-pilot:sdlc 为订单列表增加 CSV 导出。先和我确认导出的字段、权限和验收标准。
```

**Codex**

```text
$sdlc 为订单列表增加 CSV 导出。先和我确认导出的字段、权限和验收标准。
```

第一轮先确认规则。例如，列表按月份筛选后，CSV 应包含当月订单还是全部订单？确认后，Agent 会把约定写进产品上下文，作为实现和验收的依据。想看一份填写好的样例，可以参考[本地待办 CLI 的需求与交付计划](examples/small-project-context.md)。

| 你想做什么 | 可以这样说 |
|---|---|
| 查看进度 | “看看订单导出做到哪一步了。” 查询只读取已有记录。 |
| 继续已有需求 | “继续订单导出，从上次停下的地方做。” Agent 根据仓库里的进度和上下文恢复。 |
| 先看交互效果 | “用 sdlc-prototype 把这份需求做成可点击的原型。” [原型技能](skills/sdlc-prototype/SKILL.md)可独立使用。 |
| 确定界面方向 | “为调度台找真实参考，说明哪些布局有助于发现异常。和我提供的上个项目对照，看看有没有沿用不合适的构图。” |
| 核对交互改动 | “用同一批数据对比改版前后，录下导出菜单打开途中按 Esc 再重开的过程，另外核对连点后创建了几个任务。” 见[设计检查与证据](skills/sdlc/references/roles/design.md)。 |

## 工作流程

一条需求（Requirement）描述要解决的问题和验收标准。进入交付时，为它建立一个交付项（Feature），再拆成实现任务（Task）。同一仓库可以并行跟踪多条需求。

同一 Feature 的独立 Task 满足并行条件时默认使用隔离 worktree，按[协作纪律](skills/sdlc/references/collaboration-discipline.md#54-多-agent-task-分支协议)串行集成与恢复。

```text
产品设计    收集需求 → 明确范围和验收标准
                              ↓
软件交付                    制定计划 → 实现任务 → 验证 → 评审 → 发布
```

尚未纳入跟踪的小型、局部、可逆修改，可以直接实现并验证。已有跟踪项、明确要求完整交付的工作，以及涉及跨端协作、公共协议、持久化或并发恢复的变更，按对应阶段推进。[阶段选择规则](skills/sdlc/SKILL.md#2-入口)

交付时检查新同事能否从仓库指南找到依赖、继续开发并自测。复杂流程容易选错目录或漏跑检查时，可随源码提供轻量项目技能。每次迭代核对受影响的技能，分别说明预置依赖下的自测结果和干净安装的验证情况。[克隆后迭代与自测](skills/sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)

需要你判断的产品选择、真实体验或外部授权，会在相应步骤交给你确认。Agent 可以自行验证的部分，会按已确认的范围继续推进。[产品设计](skills/sdlc-product-design/SKILL.md) · [软件交付](skills/sdlc-software-delivery/SKILL.md)

项目启用 [Design Pilot](https://github.com/arnow117/design-pilot) 时，由它组织界面设计、专项资源选择和审美评审。SDLC 负责产品行为、可交互原型和正式验收。只安装 SDLC 也可按项目设计系统和包内参考完成原型。见[项目设计方法](skills/sdlc/references/roles/design.md#项目设计方法)。

## 进度与交接

| 目标项目中的文件 | 记录内容 |
|---|---|
| `.sdlc-v1/project.md` | 项目入口、技术栈、测试命令和已有架构文档的位置 |
| `.sdlc-v1/context/*.product.md` | 当前需求的场景、范围、业务规则和验收标准 |
| `.sdlc-v1/context/*.engineering.md` | 当前交付项的设计、任务、验证和发布证据 |
| `.sdlc-v1/state.json` | 需求、交付项和任务的进度，以及对应文档的引用 |

将状态和上下文随代码一起纳入 Git。交接前提交并推送，接手者拉取同一分支即可查询进度。

### 状态命令

从 sdlc-pilot 源码目录执行，将路径替换为目标项目的实际位置：

```bash
python3 scripts/lifecycle_state.py --repo /path/to/project status
python3 scripts/lifecycle_state.py --repo /path/to/project next
```

`status` 查看共享进度，`next` 查询下一步。有多个候选项时，先选择要推进的工作。普通方式写入生命周期正文前取得独占写权，并以实际工作树根对每个目标运行 `python3 scripts/lifecycle_state.py --repo /path/to/project check-write --path .sdlc-v1/project.md`（替换为实际目标）；退出 0 且返回 `writable` 才继续。无 `--path` 只证明布局；该检查不在返回后持锁，写入期间仍需保持独占并重查身份变化。[状态与恢复指南](skills/sdlc/references/lightweight-runtime.md)

普通 Build 和 `/sdlc loop` 在同一 Feature 内都按[就绪任务重评](skills/sdlc/references/stage-agent-protocol.md#reassess-ready-tasks)推进，无须另开模式。
例如，接口和帮助文档并行开发，客户端只依赖接口。接口分支自测通过后，先集成并复测。确认完成后，主 Agent 可以从包含接口的新提交派出客户端任务，无须等待独立的文档工作。若两项操作争用同一台设备，只错开设备使用时间。

同一交付项里调整任务先后时，先预览影响再应用：

```bash
python3 scripts/lifecycle_state.py --repo /path/to/project revise-task-dependencies \
  --feature-id FEAT-example --task-id TASK-b --depends-on TASK-a --dry-run
# 核对影响范围，将 PREVIEW_ID 换成上一步返回的 preview_id
python3 scripts/lifecycle_state.py --repo /path/to/project revise-task-dependencies \
  --feature-id FEAT-example --task-id TASK-b --depends-on TASK-a \
  --expect PREVIEW_ID --reason "先确认接口再接入"
```

`--depends-on` 是完整替换的目标集合，`--dry-run` 只读并给出预览标识；应用时带上该标识和变更理由。
上游任务重开后，受影响的下游会退回待复核，需要重新确认才能继续。[调整任务依赖与下游复核](skills/sdlc/references/lightweight-runtime.md#调整任务依赖与下游复核)

在一个 Git 仓库中查找多个组件的进度，从所选工作树根执行：

```bash
python3 scripts/lifecycle_state.py --repo /path/to/project discover
python3 scripts/lifecycle_state.py --repo /path/to/project discover --requirement-id REQ-example
python3 scripts/lifecycle_state.py --repo /path/to/project discover --requirement-id REQ-example --component packages/app
python3 scripts/lifecycle_state.py --repo /path/to/project/packages/app product-projection --requirement-id REQ-example
```

概览只读并等待选择；只有 `resolved` 的 `owner` 确认归属。重复 ID 须明确指定组件，故障时先检查提示，不创建新状态来替代恢复。旧组件记录可显式只读查询；普通写入只允许唯一健康的工作树根状态。跨组件需求在根登记一次，参与组件和共同 HEAD 的联合验收记在同一工程上下文。[参数、退出码与联合验收示例](skills/sdlc/references/lightweight-runtime.md#仓库发现与归属定位)。

目标组件缺少另一工作树中的在研记录时，先保全来源，确认命令能在两端各自的 Git 目录中取得排他锁，再执行导入并核对回执。参见[从同仓另一工作树导入单项](skills/sdlc/references/lightweight-runtime.md#52-从同仓另一工作树导入单项)。

普通 `init` 和状态写入必须以实际 Git 工作树根为 `--repo`；旧组件、混合或不确定布局须先检查并完成受控迁移；Pilot 不提供通用仓库迁移命令。Backlog/Board 只投影健康根状态。[修正开发分支登记](skills/sdlc/references/lightweight-runtime.md#51-开发分支登记迁移)支持 Git 顶层和已跟踪的组件；确认的旧组件或混合布局按该指南使用外部交接证据。

## 进一步阅读

- 验证交付结果：[Web / App 端到端验证](skills/sdlc/references/validate-modes/e2e.md) · [安全扫描](skills/sdlc/references/validate-modes/security-scan.md)
- 团队共用的工程规范由项目负责人确认，规划、实现和评审时引用原文。[项目级架构约束](skills/sdlc/references/lifecycles/software-delivery.md#项目级架构约束)
- 配置阶段协作：[阶段执行协议](skills/sdlc/references/stage-agent-protocol.md) · [T3 派工边界](skills/sdlc/references/stage-agent-protocol.md#t3-layer-boundary)
- 升级或维护插件：[版本与升级记录](CHANGELOG.md) · [文档导航](docs/README.md)
