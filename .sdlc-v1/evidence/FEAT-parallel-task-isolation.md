# v12.1.0 并行 Task 隔离与集成恢复

## 范围和实现

- 2026-12-23，`FEAT-parallel-task-isolation` 的 T01。基线 `060450043434e05e0f8d3e757cd28b4d111db729`，交付候选 `91770193656c9e90c54248953ab5ca0b0c42e41b`，分支 `main`。发布也包括基线中自 v12.0.0 起的技术路线与真实入口验证改动。
- 协议、阶段入口、T3 适配和离线示例合为一个交付单元。T01 单写者在集成工作区完成。新增规则适用于多个独立实现任务，保留单任务、只读和显式串行约定。未新增调度器或更改状态格式。
- 早期增量用共同提交创建三个真实 Git worktree，核对父目录的未提交内容和每个任务的独立输出。实现自测运行过 `bash scripts/validate-skills`，退出 0。最后调整派工措辞与排版后，`python3 -B scripts/test_worktree_isolation.py` 三项、该文件的 Ruff check 和 format --check、`git diff --check` 均退出 0。正式验证以下列候选结果为准。

## 验收证据

| 条件 | 实测和边界 |
| --- | --- |
| 独立实施、串行例外 | `test_independent_worktrees_and_outputs` 覆盖共同基线、父目录已改和未跟踪文件、各自的输入与输出。新上下文从技能入口推演了三个独立任务、共享安装目录经链接串用、既有串行、只读和单任务、未提交接口缺失等场景，区分可并行和须暂停或串行的情况。 |
| 集成与兼容 | `test_conflict_recovery_and_semantic_failure` 运行真实合并、识别冲突并中止，捕获文本可合但调用方与接口不一致，适配后再逐项集成并核对结果。预先已知的重叠按串行处理，测试模拟的是开工后才发现的冲突。 |
| 中断恢复 | 同一用例检查进行中的合并、未合入、已合入和无效提交。另在临时仓用 `LifecycleFixture` 创建两个进行中的任务，只合入 A 后中断。重读投影，`git merge-base --is-ancestor` 对 A、B 分别返回 0、1。复测 A 后仅在集成目录运行 `set-task-status` 补登 A，HEAD 不动、B 仍在进行，两个任务副本状态与原基线逐字节一致。补充实验退出 0。 |
| 重建与产物 | `test_rebuild_dependency_and_raw_digest` 从已提交的合成输入独立重建，核对锁文件和原始摘要。相同构建标识下替换模块可定位字节差异，移除依赖后旧缓存可成功、空缓存失败。 |

独立场景试读和临时 Git 示例均为离线验证。未在真实 T3 多写者、外部设备或生产项目上运行，不能据此推断所有宿主均会执行规则。

## 独立验证

2026-12-23 11:30:15–11:33:12 UTC，Python 3.15.2、Git 2.56.0。在上述候选的干净工作树上独立执行 `bash scripts/validate-skills`，退出 0，输出 `RESULT: PASS`，含 11 组 Python 测试。运行中观察到一条 ResourceWarning。验证前后 HEAD 不变。`git diff --check 0604500..HEAD`、`git diff --check` 和 Feature 投影均退出 0。T01 为 done，三处插件版本均为 12.1.0。项目索引的历史测试组数已在交接记录中改为引用测试索引。

另由主编排者使用 `git archive` 导出同一候选，解包至空目录，逐项与 Git 对象对照，276 个文件及链接一致，12 个技能入口可读，插件清单和 Feature 投影符合预期，三项隔离专测均通过。

## 初审和修正范围

独立评审检查 `0604500..9177019` 及 `v12.0.0..9177019`，两项 diff 检查退出 0。决定 `changes_requested`。尽管离线测试通过，基线未提交的 Plan 登记不会出现在新工作树里，Build 需要明确投影来源。恢复入口也需要区分授权任务目录和真正的 Feature 迁移。补验两个入口，保留首轮证据，首轮候选不发布。

## 修正后的候选与独立复验

修正版本 `26a3bc20cac85da55047d0ed596da2b22c4229fd`。沿用现有 brief 交接来自正式集成根的投影和必要只读内容，核实宿主分配的实际落点。恢复时先辨认任务与集成目录，授权任务不改变 Feature 登记。活动分支由当前写者在安全点同步。调整限于工作流、文档索引、离线验证和本次状态，未改变生命周期命令和状态格式。

- 新增 `test_uncommitted_feature_uses_authoritative_projection`。在已经提交 Requirement 的临时仓，正式根新增尚未提交的 Feature 和两个 Task。正式根能读到两个任务，任务副本查不到 Feature 和新工程正文，正式状态不变，任务副本干净。原冲突用例增加了对 B 独有文件的保留检查。实现者四项专测、Ruff check/format 检查和 `git diff --check` 均退出 0。
- 另一名验证者仅从技能入口独立推演，覆盖宿主派工后才分配路径、任务副本缺登记、授权任务恢复、身份不明暂停、整个 Feature 移动、兄弟仍在写入时的同步。未运行真实宿主派工。
- 主编排者在一次性临时仓把补登与重建连起来实测，退出 0。用 `LifecycleFixture` 建两个进行中的任务，提交依赖 `synthetic build dependency` 及其 SHA-256 锁。各自写入 `ok A`、`ok B` 并提交。A 合入后按上面的补登步骤核对并登记。B 合并包含 A 登记的最新集成提交，核验锁和任务内容后生成两份产物（各自的任务内容、竖线、依赖字节顺序拼接）。逐项快进集成后复测，登记 B。最终从登记后的提交创建独立 worktree，确认依赖为独立文件，重建并核对原始 SHA-256。合前、合后与重建一致，A 为 `b0a4f3cd929e0199546cc5da5663203982d9731e3d04e2fe0fe99f0e017f21a3`，B 为 `fd2ed326b9799e1e3c76f8043fbc6c8925606ccca18801c1a88c036827463692`。这项补充实验与仓内彼此独立的冲突、依赖回归用例分开记录。

独立 Validate 在 2026-12-23 的冻结快照上运行 `bash scripts/validate-skills`，耗时 223.88 秒，退出 0，输出 `RESULT: PASS`。11 组共 317 项，无失败或跳过。观察到两次测试 HTTP 500 对象隐式清理的 ResourceWarning。两次 `git diff --check`（修正范围及自 0604500 起）均退出 0。三处元数据均为 12.1.0。

`git diff --binary --no-ext-diff --no-textconv 91770193656c9e90c54248953ab5ca0b0c42e41b -- .` 的 SHA-256 在独立测试前后及提交后均为 `967b8b75a58c1adb429e22c5ceb6b4713195ffaffe5b2a0d3afbb08e453d4248`。主编排者复核 276 个跟踪文件的路径、模式、链接和内容一致，运行器、用例、配置及 Python 3.15.2、Git 2.56.0 环境不变。独立验证者核对提交后绑定本版本。再次从本版本 `git archive` 提取至空目录，276 个文件和链接逐项比对、12 个技能入口、插件清单、Feature 投影及四项隔离专测通过。

## 独立复审与接纳

复审检查 `9177019..26a3bc2` 和相关入口。修正范围、`0604500..26a3bc2` 及 `v12.0.0..26a3bc2` 的 `git diff --check` 均退出 0。两项发现已解决，未发现新的阻塞问题。确认活动写者在安全点重验，主 Agent 不改正在写入的任务目录。独立复审决定 `approved`。主编排者核对投影、验收证据和兼容性后接纳。

## 发布准备与恢复

用户授权完成本轮改进后发布 SDLC。目标为 GitHub 公共仓库 `arnow117/sdlc-pilot` 的稳定源码发行 `v12.1.0`，无自建二进制附件、数据库迁移或线上服务变更。批准的实现版本为 `26a3bc20cac85da55047d0ed596da2b22c4229fd`。发布时允许 main 仅多出交接记录。

| 动作 | 原状、预期和回执 |
| --- | --- |
| 快进 main 与推送带注释标签 | 原 `refs/heads/main` 为 `060450043434e05e0f8d3e757cd28b4d111db729`，目标为上述候选及随后仅含 SDLC 交接记录的提交。新建 `refs/tags/v12.1.0`，解引用必须是批准的实现。原子推送后用 `git ls-remote origin refs/heads/main 'refs/tags/v12.1.0*'` 核实。 |
| GitHub 源码包 | 从 `repos/arnow117/sdlc-pilot/tarball/v12.1.0` 读取交付物。新目录解包并逐项核对 Git 内容、版本、技能和投影，运行隔离专测。 |
| 正式 Release | 前一稳定版本 `v12.0.0`，目标 [v12.1.0](https://github.com/arnow117/sdlc-pilot/releases/tag/v12.1.0)。用 `gh release view v12.1.0` 和仓库 `releases/latest` 查询发布 ID、标签、时间及公开状态。 |
| 记录回执 | 回读 Feature、批准指纹及交付提交后，单独提交和推送状态及本记录，复核远端。 |

中断或回执未知时先对照远端操作标识和实物，不重复推送、重发或改写标签。异常时停止推广，已核实可取回的上一稳定版本为 [v12.0.0](https://github.com/arnow117/sdlc-pilot/releases/tag/v12.0.0)（`fb72c1fdd07022041901475fbd6854d25739cda4`），可重新分发其原始源码并核对清单。新的修正按正常提交和新版本交付。

## 发布与分发回执

- 发布前从交付提交做了独立试装。在临时目录解包后按 README 建立 Codex 技能链接，12 个入口可读，主入口和 Build 的本地相对链接、阶段协议与恢复引用可达。试装退出 0，已清理临时目录。
- `git push --atomic origin HEAD:refs/heads/main refs/tags/v12.1.0` 退出 0，远端 main 从 `0604500` 快进到 `a391087e308b1e339fe899f905772a09bc84eb74`，仅比验收版本多出状态和证据。带注释的标签对象 `9363a63f41481f2e1435c6ef4c55a3d5e2b0c7bb` 解引用为 `26a3bc20cac85da55047d0ed596da2b22c4229fd`。
- 通过 GitHub 的 `tarball/v12.1.0` 下载源码并在新目录解包。本次归档 1,186,235 字节，SHA-256 为 `f8da430080315f7e1cd128b6d4bd634a2cfc3c7ee56a0f72a0e0ab70549885e9`。自动生成的压缩包可能重新打包，版本以提交和解包内容为准。276 个文件及链接与批准版本逐项一致，插件元数据、12 个技能入口及 Feature 投影核对通过，`python3 -B scripts/test_worktree_isolation.py` 运行四项通过，退出 0。
- `gh release create v12.1.0 --verify-tag --latest` 成功。[GitHub Release](https://github.com/arnow117/sdlc-pilot/releases/tag/v12.1.0) 的 ID 为 `494500786`，发布时间 `2026-12-23T11:49:54Z`。从 Release、latest 和标签对应的提交回读确认公开、正式、最新，发布说明一致，未附加独立二进制资产。未触发回滚。

技术观察未发现版本、内容或入口异常。源码发行没有生产遥测，尚无真实项目多写者样本。按产品上下文的发布后观察计划，下次在首个符合条件的并行项目检查宿主分配、输入与产物归属、恢复和重复接收情况。
