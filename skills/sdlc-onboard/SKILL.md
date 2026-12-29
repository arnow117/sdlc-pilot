---
name: sdlc-onboard
description: >
  测绘已有项目并创建 .sdlc-v1/project.md。记录技术栈、入口、约定、测试命令、surface map、
  风险和部署线索，供后续角色与验证方式选择。只读源码，不推进 Requirement 或 Feature。
---

# sdlc-onboard — 建立项目上下文

唯一交付物是 `<repo>/.sdlc-v1/project.md`。已有文件时做局部刷新，保留仍成立的事实。

## Orchestrated mode

遵循 [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md)。若尚未初始化，主 Agent 先执行
`init`；onboard Agent 只写 `project.md` 并返回证据和上下文候选，不改 `state.json`。

## 输入与边界

- 目标仓库必须明确。
- 创建或更新 `project.md` 前先取得工作树独占写权，并以实际 Git 根执行 `python3 <sdlc-pilot>/scripts/lifecycle_state.py --repo <根> check-write --path .sdlc-v1/project.md`；退出 0 且 `writable` 才继续。对其他正文目标逐个指定相对根路径检查。无 `--path` 只证明布局；检查返回后不持锁，须比较路径身份，出现漂移时停止并重查。按[正文写入条件](../sdlc/references/lightweight-runtime.md#生命周期正文写入条件)安全创建缺失父级并在写入期间保持独占。旧组件、混合或未知布局、未结清迁移和权限失败均停止正文写入；`discover` 不证明可写。Build 后局部刷新同样适用。
- 采集阶段只读源码、配置与项目说明；不要顺手修代码。
- 不创建 Requirement、Feature 或 Task。
- 当前 onboard Agent 自行完成采集并只写 `project.md`；若主 Agent 需要额外有界分析，派工规则由
  [`stage-agent-protocol.md`](../sdlc/references/stage-agent-protocol.md) 决定。
- `repo-context-creator` 是可选的长期工程上下文提供者；缺失、过期或格式不兼容时不阻塞 onboard，也不写入 `.repo-context/`。

## 流程

1. 若 `.sdlc-v1/state.json` 不存在，仅在初始化已获授权且目标是无旧状态的实际 Git 工作树根时先调用 `lifecycle_state.py --repo <repo> init`；命令拒绝或失败时停止，不写 `project.md`，按提示定位已有状态或排除故障。
2. 先读根 `AGENTS.md` 和当前代码范围内最近的 scoped `AGENTS.md`。若同时存在 `.repo-context/manifest.yaml` 与 `.repo-context/evidence.json`，读取当前 `HEAD`，并只在两份文件声明相同 `analyzedCommit`、相同 `evidenceDigest` 且该 commit 等于当前 `HEAD` 时，将它们作为已验证的长期上下文索引：读取其中列出的既有 canonical 文档路径。缺失、无法解析或不匹配时，标记为 `none` 或 `stale`，继续从源码和配置采集；不要调用、依赖或改写 repo-context 的脚本和文件。索引 `none`/`stale` 不能跳过已知相关规范：按 [`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)直接核对当前范围内已知相关 canonical 正文、确认来源及适用性，把路径、状态与缺口记入 project 索引；onboard 只维护事实、路径和缺口，不编写或批准长期正文。
3. 收集可验证事实：
   - 语言、框架、依赖和外部系统；
   - 启动入口、路由、CLI、数据入口；
   - 测试、构建、类型检查和部署命令；
   - 目录约定、项目指令、敏感区域和已知风险。
   - 按[克隆后迭代与自测](../sdlc/references/lifecycles/software-delivery.md#12-克隆后迭代与自测)索引稳定开发入口、已有项目技能和缺口。
4. 将代码区域归纳为 surface map：`name → globs → roles → validate modes`。
5. 按 [`role-routing.md`](../sdlc/references/role-routing.md) 检查角色和验证方式是否合法。
   按 [`security-scan`](../sdlc/references/validate-modes/security-scan.md) 记录实际已知的安全工具、适用范围、版本和持久产物入口或准备缺口；不保存凭据、猜测可用性或自动安装。
   Web 或移动 App 项目同时按 [Web 验证约束](../sdlc/references/validate-modes/e2e.md#web) 或
   [App 验证约束](../sdlc/references/validate-modes/e2e.md#app) 记录验证入口、测试资产 / 产物位置和环境准备缺口，
   不将已有其他测试套件等同于满足该方式的要求。
6. 按输入与边界中的规则，在实际写入前重新执行 `check-write --path .sdlc-v1/project.md`，再按下节的项目上下文结构写入 `.sdlc-v1/project.md`；可复用
   [`PROJECT.md`](../sdlc/references/templates/PROJECT.md) 模板。
7. 向用户展示 surface map、长期上下文来源和不确定项；确认后定稿。

空仓库可以记录当前已验证的文件、目录、HEAD 和缺口；计划入口必须在正文中明确标为 `planned` 或 `NOT_RUN`，不能充当实际命令、通过结果或 surface 事实。`project.md` 的六个 `commands` 键仍保留，尚未确认的值为 `none`。

## Build 后的局部刷新

`project.md` 的指定写者仍是 onboard Agent。Build 只能通过现有结果中的 `project_candidates` 提出已变化的入口、命令、配置、环境、资源、surface 或长期来源；主 Agent 在明确的后续 onboard brief 中交给该写者。代码修复、测试数、覆盖率、候选 commit、HEAD 或 Feature 阶段变化不触发刷新。该 Agent 用同一 revision、配置与环境的证据刷新受影响事实并保持显式 stage handoff，不为复述已经证明的 correctness 再跑完整套检查。证据缺失、已过期，或命令/环境确有不确定性时，运行与缺口相称的新检查。

## project.md 必备内容

```text
项目定位
技术栈及选择原因
启动与代码入口
测试/构建/类型检查命令
验证工具、测试资产、产物归档与准备缺口
surface map
工程约定与禁止事项
已知风险
部署目标与配置位置
长期工程上下文来源（AGENTS、canonical 文档路径、evidence commit，或 `none`/`stale`）
```

surface map 中的角色取值来自角色卡目录，验证方式来自 `validate-modes/`。项目特化规则优先于通用路径规则。

## 完成条件

- `project.md` 中没有占位符和未经标记的猜测。
- 每个主要代码目录已归入一个 surface，或明确列为未归类。
- 每个 surface 都有有效 globs、角色和验证方式。
- 实际存在并已确认的测试、构建与类型检查命令均以实际命令记录；空仓库或未验证能力的六个 `commands` 值为 `none`，计划/`NOT_RUN` 在正文单列并记为风险。
- 长期工程上下文只记录已验证路径与 commit，不复制正文；不可用时明确原因。项目级架构约束的正文维护与确认归属见
  [`§2 项目级架构约束`](../sdlc/references/lifecycles/software-delivery.md#项目级架构约束)：长期来源事实变化时 onboard
  只局部刷新导航，不在本阶段确认或修订规范正文。
- 只修改了 `.sdlc-v1/project.md`。

完成后返回项目上下文路径、surface 数量、主要测试命令和建议的下一阶段。
