# ![SDLC Pilot](docs/images/sdlc-pilot.jpg)

**从需求到发布，换个会话接着做。**

SDLC Pilot 为 **Claude Code 和 Codex** 提供 12 个开源技能。它把需求拆成可验收的任务，让你查到哪次提交通过了验证和评审。产品决定、开发进度和发布记录随 Git 一起交接。

[安装](#安装) · [上手](#第一次使用) · [流程](#工作流程) · [交接](#进度与交接) · [English](README.en.md)

## 昨天说的订单导出，做到哪了？

> 筛选后有 126 笔可见订单，当前页只显示 20 笔。点「导出 CSV」，应该拿到多少笔？

假设你选了 **126 笔**，并要求只导出当前账号有权查看的订单。SDLC Pilot 会把这个决定记进需求，拆出筛选、权限和下载任务。验收时，用同一组订单核对 CSV 里的订单号，漏掉第 21 笔也能查出来。

![SDLC Pilot 示例看板。左侧订单导出已完成筛选，正在处理权限，下载待办。右侧保存常用筛选条件已完成规划。](docs/images/board.png)

*由[内置看板](scripts/board.py)根据示例仓库生成。订单导出的筛选已完成，权限检查正在做，下载还没开始。*

现在换台电脑，拉取已经提交并推送的分支，打开新会话。

```text
$sdlc 继续 REQ-01 订单导出。
先告诉我上次确定了哪些规则，哪一步还没做完。
```

如果只问「下一步做什么」，`next` 会列出订单导出和保存筛选条件两项工作，等你选择。你可以自己[生成看板并查询下一步](#状态命令)。

## 安装

**Claude Code** · 在会话中从插件市场安装。

```text
/plugin marketplace add arnow117/sdlc-pilot
/plugin install sdlc-pilot@sdlc-pilot
```

**Codex** · 在 macOS 或 Linux 终端运行。保留克隆目录，链接才能持续生效。脚本遇到已有的同名技能会跳过并打印路径。

```bash
git clone https://github.com/arnow117/sdlc-pilot.git
cd sdlc-pilot
mkdir -p "$HOME/.agents/skills"
for skill in "$PWD"/skills/*/; do
  dest="$HOME/.agents/skills/$(basename "$skill")"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    echo "Skipped existing skill: $dest"
  else
    ln -s "${skill%/}" "$dest"
  fi
done
```

如有跳过，先确认同名技能指向这份安装，避免混用版本。状态工具需要 Git 和 Python 3。

## 第一次使用

在**你要开发的项目**里新开会话。选一条发送，先试着把需求说清楚。

**Claude Code**

```text
/sdlc-pilot:sdlc 为订单列表增加 CSV 导出。先和我确认筛选范围、字段、权限和验收标准，暂不写代码。
```

**Codex**

```text
$sdlc 为订单列表增加 CSV 导出。先和我确认筛选范围、字段、权限和验收标准，暂不写代码。
```

接下来按你的目标继续。日常使用只需记住上面的主入口。

| 目标 | 可以这样说 |
| --- | --- |
| 看交互 | 先做一个可点击的原型，让我试试筛选、导出和无权限时的提示。 |
| 开始交付 | 按确认过的规则拆任务并实现。用超过一页的订单验证，再做代码评审。 |
| 只看进度 | 订单导出还有哪些任务？只查询，先别改。 |
| 准备发布 | 确认验证和评审对应哪个提交，列出还缺的证据和需要我批准的操作。 |

想看一份完整的文档样例？从[本地待办 CLI 的需求与交付计划](examples/small-project-context.md)开始。

## 工作流程

一条需求（Requirement）说明用户要解决的问题。进入交付后，交付项（Feature）关联工程方案和任务（Task）。一个仓库可以同时跟踪多条需求。

| 阶段 | 拿订单导出来说 | 留下什么 |
| --- | --- | --- |
| [产品设计](skills/sdlc-product-design/SKILL.md) | 导出当前页还是全部筛选结果？谁有权限？ | 业务规则、范围和验收标准 |
| [计划](skills/sdlc-plan/SKILL.md)与[实现](skills/sdlc-build/SKILL.md) | 哪些筛选逻辑能复用？下载依赖哪个接口？ | 工程方案、任务依赖和代码 |
| [验证](skills/sdlc-validate/SKILL.md)与[评审](skills/sdlc-review/SKILL.md) | 126 笔是否完整？没有导出权限的账号会被拒绝吗？ | 对应 Git 提交的检查结果、评审意见和待验项 |
| [发布](skills/sdlc-ship/SKILL.md) | 实际发布了哪个版本？上线后怎样发现导出失败？ | 发布记录、观察结果与后续问题 |

**只改一处文案呢？** 尚未跟踪、小范围、可逆的修改可以直接实现并验证。已跟踪的工作，或涉及跨端、公共协议、持久化、并发恢复的变更，按[阶段选择规则](skills/sdlc/SKILL.md#2-入口)推进。产品选择、真人体验和外部授权由你确认。

**可以同时开发吗？** 同一交付项内，满足条件的独立任务默认用隔离的 Git worktree 并行实现，依次集成和复测。比如接口和帮助文档并行，接口集成后，客户端就能开始接入。普通 Build 和 `/sdlc loop` 都按这个规则推进。详见[任务分支协议](skills/sdlc/references/collaboration-discipline.md#54-多-agent-task-分支协议)和[就绪任务重评](skills/sdlc/references/stage-agent-protocol.md#reassess-ready-tasks)。

**需要界面设计吗？** [原型技能](skills/sdlc-prototype/SKILL.md)可以单独使用。项目选用 [Design Pilot](https://github.com/arnow117/design-pilot) 后，由它比较界面方向、选择设计资源并组织审美评审。SDLC Pilot 负责产品行为、交互原型和正式验收。只安装 SDLC Pilot 也能按已有设计系统做原型。[设计与交接](skills/sdlc/references/roles/design.md#项目设计方法)

## 进度与交接

| 目标项目中的文件 | 记录内容 |
|---|---|
| `.sdlc-v1/project.md` | 项目入口、技术栈、测试命令和已有架构文档的位置 |
| `.sdlc-v1/context/*.product.md` | 当前需求的场景、范围、业务规则和验收标准 |
| `.sdlc-v1/context/*.engineering.md` | 当前交付项的设计、任务、验证和发布证据 |
| `.sdlc-v1/state.json` | 需求、交付项和任务的进度，以及对应文档的引用 |

将状态和上下文随代码一起纳入 Git。交接前提交并推送，接手者拉取同一分支即可查询进度。

接手时先核对分支和提交，再看任务状态及验收依据。项目指南应说明依赖、启动和自测方法，区分已有环境里的自测与全新安装验证。见[克隆后迭代与自测](skills/sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)。

可以直接说“给这个项目生成自检”“把自检同步到最新需求”或“看看自检有没有漏覆盖”。明确要求生成或安装自检 skill 时，使用项目技能入口。沿用项目现有指南和测试，需要时采用[轻量模板](skills/sdlc/references/templates/PROJECT-SELF-CHECK.md)或[可运行示例](skills/sdlc/references/templates/project-self-check/README.md)。请求的处理方式见[项目自检的独立请求](skills/sdlc/references/lifecycles/software-delivery.md#项目自检的独立请求)。

### 状态命令

从 SDLC Pilot 源码目录运行，把 `/path/to/project` 换成已经使用 SDLC Pilot 的目标仓库根目录。

```bash
project=/path/to/project
python3 scripts/lifecycle_state.py --repo "$project" status
python3 scripts/lifecycle_state.py --repo "$project" next
python3 scripts/backlog.py board --root "$project" --out "$project/_board.html"
```

`status` 查看进度摘要，`next` 查询下一步。在浏览器打开目标项目里的 `_board.html` 就能看任务明细。这个命令会覆盖同名文件。它是只读快照，进度变化后重新生成。分享前注意图中可能包含本地路径和项目资料。

<details>
<summary>维护项目记录、调整任务依赖和恢复多组件仓库</summary>

普通方式写入生命周期正文前取得独占写权，并以实际工作树根对每个目标运行 `python3 scripts/lifecycle_state.py --repo /path/to/project check-write --path .sdlc-v1/project.md`（替换为实际目标）。退出 0 且返回 `writable` 才继续。无 `--path` 只证明布局。该检查不在返回后持锁，写入期间仍需保持独占并重查身份变化。[状态与恢复指南](skills/sdlc/references/lightweight-runtime.md)

同一交付项里调整任务先后时，先预览影响再应用。

```bash
python3 scripts/lifecycle_state.py --repo /path/to/project revise-task-dependencies \
  --feature-id FEAT-example --task-id TASK-b --depends-on TASK-a --dry-run
# 核对影响范围，将 PREVIEW_ID 换成上一步返回的 preview_id
python3 scripts/lifecycle_state.py --repo /path/to/project revise-task-dependencies \
  --feature-id FEAT-example --task-id TASK-b --depends-on TASK-a \
  --expect PREVIEW_ID --reason "先确认接口再接入"
```

`--depends-on` 是完整替换的目标集合，`--dry-run` 只读并给出预览标识。应用时带上该标识和变更理由。
上游任务重开后，受影响的下游会退回待复核，需要重新确认才能继续。[调整任务依赖与下游复核](skills/sdlc/references/lightweight-runtime.md#调整任务依赖与下游复核)

在一个 Git 仓库中查找多个组件的进度，从所选工作树根执行。

```bash
python3 scripts/lifecycle_state.py --repo /path/to/project discover
python3 scripts/lifecycle_state.py --repo /path/to/project discover --requirement-id REQ-example
python3 scripts/lifecycle_state.py --repo /path/to/project discover --requirement-id REQ-example --component packages/app
python3 scripts/lifecycle_state.py --repo /path/to/project/packages/app product-projection --requirement-id REQ-example
```

概览只读并等待选择。只有 `resolved` 的 `owner` 确认归属。重复 ID 须明确指定组件，故障时先检查提示，不创建新状态来替代恢复。旧组件记录可显式只读查询。普通写入只允许唯一健康的工作树根状态。跨组件需求在根登记一次，参与组件和共同 HEAD 的联合验收记在同一工程上下文。[参数、退出码与联合验收示例](skills/sdlc/references/lightweight-runtime.md#仓库发现与归属定位)。

目标组件缺少另一工作树中的在研记录时，先保全来源，确认命令能在两端各自的 Git 目录中取得排他锁，再执行导入并核对回执。参见[从同仓另一工作树导入单项](skills/sdlc/references/lightweight-runtime.md#52-从同仓另一工作树导入单项)。

普通 `init` 和状态写入必须以实际 Git 工作树根为 `--repo`。旧组件、混合或不确定布局须先检查并完成受控迁移。Pilot 不提供通用仓库迁移命令。Backlog/Board 只投影健康根状态。[修正开发分支登记](skills/sdlc/references/lightweight-runtime.md#51-开发分支登记迁移)支持 Git 顶层和已跟踪的组件。确认的旧组件或混合布局按该指南使用外部交接证据。

</details>

## 进一步阅读

- 验证交付结果可参考[Web / App 端到端验证](skills/sdlc/references/validate-modes/e2e.md) · [安全扫描](skills/sdlc/references/validate-modes/security-scan.md)
- 团队共用的工程规范由项目负责人确认，规划、实现和评审时引用原文。[项目级架构约束](skills/sdlc/references/lifecycles/software-delivery.md#项目级架构约束)
- 配置阶段协作可参考[阶段执行协议](skills/sdlc/references/stage-agent-protocol.md) · [T3 派工边界](skills/sdlc/references/stage-agent-protocol.md#t3-layer-boundary)
- 升级或维护插件请看[版本与升级记录](CHANGELOG.md) · [文档导航](docs/README.md)

[MIT 许可证](LICENSE) · [贡献与维护](CLAUDE.md)
