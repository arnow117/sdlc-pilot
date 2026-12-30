# 三项历史功能的收尾核对

2026-12-30，维护者确认在主分支补齐三项历史记录并同步。保留原功能 ID、任务、产品正文和工程正文。本次仅核对既有交付，未创建版本、移动标签或重新执行 QDroid 迁移。历史正文中的待办描述保留当时的语境，最新进度以仓库状态和本次证据为准。

## 范围和版本

| 功能 | 原有记录 | 核对结果 |
| --- | --- | --- |
| [FEAT-branch-registration](FEAT-branch-registration.engineering.md) | 两个任务完成，旧验证绑定 `64df6f3`，评审通过，交付登记待办 | [v2.1.0](https://github.com/arnow117/sdlc-pilot/releases/tag/v2.1.0) 已提供显式迁移分支登记，提交 `71b0da7`，正式发行记录 415619964 |
| [FEAT-repo-discovery](FEAT-repo-discovery.engineering.md) | 唯一任务已取消，父项仍在开发 | [替代决定 DEC-000](REQ-repo-lifecycle.product.md#已替代条目) 终止了组件独立维护的方案。保留发现与精确定位能力的交付归属下一项 |
| [FEAT-repo-lifecycle](FEAT-repo-lifecycle.engineering.md) | 三个任务完成，工程记录先于实际切换，正式验证待登记 | [v12.0.0](https://github.com/arnow117/sdlc-pilot/releases/tag/v12.0.0) 已提供仓库根写入、发现及写入检查，提交 `fb72c1f`，正式发行记录 481799803 |

## 被替代方案的处理

现有 `cancel-requirement` 只适用于未绑定的需求。经授权对已绑定的这一对记录执行一次仓库维护，在 `scripts/lifecycle_state.py` 的 `_mutate` 事务中复核原始状态、双向关联、原审批摘要、替代决定、唯一任务、活跃依赖及交付记录。先在内存核对结果，再由运行时持锁校验并原子写入。对任务仍活跃、有活跃依赖、已有验证结果和重复执行的四种输入均拒绝操作。

2026-12-30 10:53:31 UTC，`REQ-repo-discovery` 从 `in_delivery`、`FEAT-repo-discovery` 从 `in_progress` 同步转为 `cancelled`。读回核对相对操作前仅这两项的状态与更新时间改变。`TASK-repo-discovery-cli` 保持取消，规格和方案快照匹配，保留历史关联。没有为该项登记交付，也没有新增公共转换命令。

## 版本与分发核对

- 本次以 [v12.11.0](https://github.com/arnow117/sdlc-pilot/releases/tag/v12.11.0) 的 `4a7747eb38f5d189392452e5101a2746e9a3d468` 为补验候选。三份 GitHub 发行记录均为正式版，远端附注标签解引用与本地提交一致。v12.11.0 的发行记录为 503731734。登记时间采用实际操作时间，首发时间见上表的发行记录。
- 18:50 至 18:53（新加坡时间），检查三个标签导出目录的插件版本和 CLI 帮助。重新下载 v12.11.0 源码包，本次 SHA-256 为 `d44d30924884e64145b9f30fb026bc818e449d48f4f97655402993f07701e7e1`。按 Git 对象逐一比对 287 个文件和 1 个符号链接，路径、内容和可执行标记一致。
- 在 Git 导出目录及独立解包的 GitHub 源码目录分别用 Python 3.12 运行下列命令，两次均为 21 项通过，退出 0。验证范围包括发现与归属、根写入保护、分支登记迁移和交付证据保全。

```sh
cd scripts
python3 -B -m unittest test_lifecycle_state.RepositoryDiscoveryTest \
  test_lifecycle_state.RepositoryRootSafetyTest \
  test_lifecycle_state.LifecycleStateTest.test_migrate_feature_branch_updates_only_the_open_feature_registration \
  test_lifecycle_state.LifecycleStateTest.test_migrate_feature_branch_preserves_delivery_evidence_and_other_records \
  test_lifecycle_state.LifecycleStateTest.test_migrate_feature_branch_rejects_closed_unknown_stale_and_repeated_requests -v
```

## QDroid 迁移的独立证据链

[根生命周期需求](REQ-repo-lifecycle.product.md) 的 AC-04 至 AC-09 涉及已经完成的下游迁移。2026-12-30 复核 2026-12-14 的原始回执及提交对象，未重复切换。以下文件名相对于维护方保留的 `workspace/20261214-qdroid-root-migration`，私有工作树和备份不随插件分发。

- AC-04 至 AC-07。预演 `trial-ec5b0ef0.json`、执行 `applied.json`、核对 `after.json` 的计划 SHA-256 均为 `10a98aaf4a603329111cfbe9b7eebc458dd18cc3c6e5dd929da9b3e6c4c4bc55`，结果为 `complete` 且 `pending=false`。核对 54 项输出和 75 个历史审批点。迁移前后保留了原有 18 项匹配、53 项缺失、4 项过期的区别，未重写旧审批结论。
- AC-08。QDroid 提交 `7fb61a23604b41a969c807f48d988e039960700b` 根状态 SHA-256 为 `cd2026c395edbdc7be34e8621a191c2588f7b1de13c996d0eb72fe5ad4472c1a`，与执行回执一致。保留两组件的 24 条需求、17 个功能，三个退役组件的 7 条需求和 4 个功能退出活跃状态。旧记录见迁移前 Git 历史与备份，保留路径、文档和许可处置见 `cutover.md`。
- AC-09。按 `ac09/rc1-7fb61a/RESULT.md` 复核上述同一提交。Bridge 和 DSH 构建、类型检查和联合场景退出码均为 0，`fixture-sanitized.json` 记录 `passed`、提交、查询、取消及清理完成。两个依赖锁与该提交逐一核对。历史测试文件取自 `e461af59`，摘要与记录一致。先前现场版运行未通过，最终结果仅覆盖标准 rc.1 软件环境。没有据此认定真机、现场版宿主或其他在研工作通过。

## AC-09 联验补充指南

2026-12-30 首次独立补验未通过。对 QDroid 的 `7fb61a2` 用 `git cat-file -e` 检查时，历史用例和合同均退出 128。QDroid 原版根项目说明 所述的联合软件验收需要额外的测试输入。以下步骤补全该次迁移的复验入口，只适用于绑定的历史提交。

从 QDroid 仓库根执行。先确认本地已有下面两个提交，缺少测试来源时可从同一上游的 `v0.2.0` 标签取得。命令将两组件、根说明和历史测试放进全新临时目录。请保留新目录路径以便复核后清理。

```bash
set -eo pipefail
candidate=7fb61a23604b41a969c807f48d988e039960700b
fixture=6f9cbf36c6a16241aee151bc973810182d1a22f8
testfile=dsh-qdroid/tests/e2e-robot/robot-panel.e2e.ts
trial=$(mktemp -d)
printf '%s\n' "$trial"
git archive "$candidate" dsh-qdroid qdroid-bridge docs/development.md .sdlc-v1/project.md | tar -x -C "$trial"
mkdir -p "$trial/dsh-qdroid/tests/e2e-robot"
git show "$fixture:$testfile" > "$trial/$testfile"
(
  cd "$trial"
  echo "96659f8380d227b0b7dbea70bf5b3f4eff33132642b94ead8f412a795230f2c6  $testfile" | shasum -a 256 -c -
  echo '1c6244e1151ce87f4f9b8fcadf2bce50acb1557fe6ce56000949b4a8492f0ed4  dsh-qdroid/package-lock.json' | shasum -a 256 -c -
  echo 'f813063b9f62f822dcf7c16f4521584f39d36c264752c8ea6a2a9590910d1b67  qdroid-bridge/uv.lock' | shasum -a 256 -c -
  grep -F 'tests/e2e-robot/*.e2e.ts' dsh-qdroid/robot-e2e.config.ts
  test -s "$testfile"
)
```

- **输入身份**。标签中的用例与原报告 `e461af59c6fab31762d1bcb1b114768c3c204089` 中的同路径文件逐字节一致。只取测试文件，产品代码、配置、锁和构建均来自 `candidate`。两处旧 README 合同链接的替代入口为 `git show 806585cf08882bd4304295c32159702f81e4d36a:dsh-qdroid/docs/robot-task-v1.md` 中的第 8.1 节和第 10 节，内容与历史合同一致，SHA-256 为 `baf88a849ebf238fcbabfc5d230adaea14d0a0f53885f382bf07fbdb98aedb34`。历史第 10 节的旧锚点文字已改变，请按标题定位。
- **构建和联验**。按临时副本的 `.sdlc-v1/project.md`、`docs/development.md` 和组件依赖锁准备环境。在 `qdroid-bridge` 用 Python 3.10 执行 `.venv/bin/python -B scripts/build_rpk.py --profile bridge --output-dir <新隔离目录>`，在 `dsh-qdroid` 执行 `npm run typecheck` 和 `npm run build`。复现历史软件环境时，运行阶段使用标准版 DSH 及配套包 `0.2.2-rc.1`。按脚本要求提供独立的 `DSH_T01_OFFLINE_ROOT`、本次 `DSH_T01_BRIDGE_ROOT`、`DSH_T01_PYTHON` 和已核验的 `DSH_T01_DEPENDENCIES`。在插件目录运行 `node scripts/run-dsh-fixture-v04.mjs --host 127.0.0.1 --web-journey`。不接入设备。
- **通过条件**。比对两端锁、RPK 和安装清单，核对已执行 `robot-panel-e2e`、提交、查询、取消、子进程退出与端口清理。历史 RPK 的 SHA-256 为 `4d7b334c435e356a3088b983cfe55efbdd3028e2db1849f405613608ca4704e2`，DSH 安装清单为 `99c8632ce4514ded2ee1cba1061ec28261b5dc7d1dcd9a4f01037de773823bf5`。本次补验复现输入准备并复核原始构建及联合运行记录，未重跑设备、构建或浏览器。历史提交自身仍不含这两份文件。

## 独立验证

2026-12-30 18:50 至 18:58（新加坡时间），在 v12.11.0 导出的独立候选上验证。默认验证环境为 Python 3.15.2、Git 2.56.0。复用同一实现的 `bash scripts/validate-skills` 日志，11 组 436 项通过，退出 0。定向测试及原始读回另列如下。

| 验收 | 检查与观察 |
| --- | --- |
| 分支登记 1–3 | `python3 -B scripts/test_lifecycle_state.py -v -k branch_migration -k migrate_feature_branch` 共 15 项通过。用临时仓重放真实 CLI，两进程竞争原登记，退出码分别为 0 和 2。只有目标分支及时间变化，旧预期值被拒绝 |
| 分支登记 4–8 | 核对写者交接与只读恢复说明、写入后失败的判据及 CLI 帮助。独立执行 `LifecycleStateTest.test_migration_to_a_different_implementation_cannot_bypass_approved_delivery` 通过。分离 HEAD 下只读查询成功。辅助探针初次对错误文本断言不符，核正后复跑退出 0 |
| 根入口 AC-01 至 AC-03 | `scripts/test_lifecycle_state.py` 的 RepositoryDiscoveryTest、ProseWritePathTest、RepositoryRootSafetyTest、ComponentImportTest、ComponentImportSameBasenameTest、ComponentBranchMigrationTest 共 101 项及 `scripts/test_backlog.py` 9 项通过，退出 0 |
| 迁移 AC-04 至 AC-08 | 在与原受控工具匹配的历史运行时 `d831a1a` 执行 `python3 -B test_migrate_repo.py -v`，隔离夹具 57 项通过，退出 0。核对备份的 73 个成员和 54 项提交产物，v12.11.0 实际查询 41 个对象的验收点，逐条与前像一致。活跃状态保留 71 项任务，退役记录未进入候选 |
| 联验 AC-09 | 原始构建和软件联验通过。首次核对发现复现输入缺口，已于 11:00:06 UTC 登记失败，修正和复核见上节及后续记录 |

分支登记旧版正式验证和评审可在 `9447e91` 查询。该旧记录没有规格与方案指纹，本次不倒填历史批准。仓库根统一生命周期沿用原始规格和方案正文，两个审批点均匹配。为保持已绑定的原文，本记录与它们分开保存。

### AC-09 复验结论

19:02（新加坡时间），独立验证者在新建临时目录按补充指南提取输入，退出 0。用例匹配配置的唯一测试路径，与原联验所用文件字节一致，两个依赖锁和合同摘要均匹配。复核原有同版构建、联验与清理结果后，AC-01 至 AC-09 均符合本次验收范围。首次失败及历史提交本身缺少的两个文件仍见上文。

## 评审和交付读回

- 2026-12-30，独立评审核对分支登记迁移的实际命令、并发和故障反例、分发包及摘要后批准。CLI 于 11:05:43 UTC 记录评审，11:05:55 UTC 登记该功能在 v12.11.0 上的现有交付，发布与验证使用同一实现提交。旧方案取消的前后投影差异也通过独立复核。
- 复验期间，共用的开发工作树出现未纳入范围的说明文档改动。写入前检查发现差异并停止该处登记，转用同一标签、同一提交的独立主分支副本，仅带入本次跟踪记录。未改动其他开发内容。
- 2026-12-30，仓库根统一生命周期的独立复评确认 AC-01 至 AC-09 有适用证据，11:07:34 UTC 登记批准，11:07:35 UTC 登记 v12.11.0 的现有交付。规格、方案、验证和评审的正文指纹均匹配。两项验证和交付版本均为上文已分发的 `4a7747e`。后续上游文档提交 `cef4277` 只涉及两份 README 和两张图片，未纳入本次发布认定。
- 全部 15 对记录中，14 对已发布，1 对已取消。对比维护前状态，其他 12 对未变，本次涉及的任务、历史规格和方案指纹未改。根查询 `next` 返回 `done`，没有候选。
- 观察范围为源码分发、临时仓命令与绑定版本的 QDroid 迁移回执，没有生产流量或设备观测。后续如发现分发版本或归属错误，应先核对本记录和 Git 回执，再按实际错误范围纠正登记，勿重发版本或重跑迁移。
