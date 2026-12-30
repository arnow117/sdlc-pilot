# Changelog

遵循语义化版本。格式参考 Keep a Changelog。

以下按源码版本列出变更。查找已发布的安装版本，见 [GitHub Releases](https://github.com/arnow117/sdlc-pilot/releases)。

## [Unreleased]

## [12.12.0] — 2026-12-30

### 项目自检随需求迭代

- 可以直接说“给这个项目安装自检技能”或“看看这次改动有没有漏测”。项目可复用现有指南和测试，也可采用轻量模板或可运行的 Python 示例。
- 从产品设计、规格到交付，各阶段对照已确认的验收场景更新自检。新增需求检查遗漏，修改行为检查旧用例，修复缺陷补充回归，废弃场景保留历史关联。
- 分别汇总必验场景的覆盖情况和当次执行结果。即使旧测试全部通过，新增场景漏测、断言变化、用例未跑和人工待验仍会单独列出。

### 升级说明

现有命令、阶段和状态格式版本 3 保持不变，无需迁移已有项目。简单项目可继续使用现有测试。可运行示例需要 Git 和 Python 3.9 或更新版本。已有项目可请求“把自检同步到最新需求”。

## [12.11.0] — 2026-12-30

### 设计方法与原型交接

- 项目选用 Design Pilot 后，由它选择视觉参考、专项方法和审美评审方式。原型复用已确认的决定，避免重复选主题或重复评审。
- SDLC 继续负责产品行为、可交互原型、工程验证和正式验收。单独安装时可使用包内的离线资料，旧版设计方法缺少资料时也可按需借用。
- 只读和离线任务沿用本地快照。刷新缓存需要网络和写入授权。

### 升级说明

命令及状态版本 3 保持不变，无需迁移或补装 Design Pilot。需要联合使用时，在项目中明确选用 Design Pilot，或在本次请求中指定。已有项目的设计规约和组件继续生效。

## [12.10.0] — 2026-12-30

### 项目技能维护与依赖验证

- 规划复杂流程、多端协作或多条验证路径时，明确容易漏掉的检查，说明沿用指南、更新或新增项目技能的理由。
- 每次迭代核对受影响的项目技能，即使本轮没有修改技能文件。修订后独立复验技能和普通文档入口。
- 分别报告使用预置依赖的自测结果和从干净环境安装、运行的结果。查明私有依赖的获取条件和交接缺口。

### 升级说明

现有命令和状态版本 3 保持不变，旧项目无需迁移或补装技能。依赖来源或安装步骤发生变化，或验收要求从零安装时，在授权的隔离副本中使用独立空缓存验证，保留开发者原有缓存。

## [12.9.0] — 2026-12-30

### 克隆后迭代与自测

- 软件交付默认检查新同事能否仅凭业务仓库和项目依赖，找到本次改动的开发入口、运行代表性操作并自测。
- 优先复用现有指南、命令和项目技能。操作复杂或容易漏步骤时，可随源码交付轻量项目技能，让它与 README 指向同一份指南。
- 验证时先按 README 或贡献指南实跑，再用 SDLC 索引排查。即使内部命令能跑通，也会保留原入口的失败记录，并核对测试能否发现关键错误。

### 升级说明

现有命令和状态版本 3 保持不变，旧项目无需迁移或补装技能。未安装 SDLC 的接手者可以按项目指南开发和自测。恢复正式交付时，仍需核对改动和验收证据。

## [12.8.0] — 2026-12-29

### 项目设计方法与原型盲评

- 产品设计、原型和设计评审在选择方案前核对项目指定的设计方法。项目已启用 Design Pilot 时，独立使用 `inspect` 比较界面也会核对目标仓和对应界面的偏好。
- 选用 Design Pilot 时可按任务选择设计、优化、比较或复验。明确观察材料与私人偏好的隔离方式，按实际变更范围复用设计证据，保留正式验证与评审职责。
- 分轮盲评先让观察者只看匿名画面，保存第一印象后再向同一位观察者说明任务。主持人需核对历史对话和自动加载的偏好，无法确认隔离时记录为普通走查。
- 只需核对操作路径时可直接说明目标，标为“仅任务检查”。只有截图时，实际操作结果仍需验证。

### 升级说明

现有命令、状态版本 3 和验收条件不变。无需迁移项目文件或安装 Design Pilot。已有观察按当时提供的材料说明限制，无需补写第一印象。

## [12.7.0] — 2026-12-28

### 界面设计

- 产品设计与独立原型可按具体交互问题查阅 Apple HIG、Material 3、Fluent 2 和 Carbon，沿用项目组件和已确认的行为。
- 新产品与整体改版可在全面开发前对关键画面做独立盲评。条件不足时采用普通走查，记录限制。模型偏好不决定是否开发。
- 设计评审结合画面证据和用户影响，给出具体改法与复验步骤。

### 升级说明

沿用现有命令和状态版本 3，无需新增工具、迁移项目文件或改变已确认的验收条件。

## [12.6.0] — 2026-12-28

### 界面设计与交互验收

- 新设计和整体改版会对照真实参考与获准使用的近期项目，说明构图取舍。局部调整沿用现有设计。
- 独立原型和 SDLC 设计角色共用微交互与关键屏检查。规划时明确对照基线，验收时分别核对截图、适用的短录屏和实际任务结果。
- 受权限、隐私或工具限制时，可用实际操作观察记录、带时间的轨迹或连续帧核对相应事实。必要项缺少证据时保留未验证结论。

### 升级说明

现有命令和状态版本 3 保持兼容，无需迁移项目文件或安装额外技能。静态调整无需例行录屏。已确认的计划沿用原验收条件，仍然适用且充分的证据无需补拍。

## [12.5.0] — 2026-12-27

### 新增

- `import-feature` 可从同仓另一工作树的对应组件导入一项在研记录和三份原文，保留批准差异，支持按回执显式恢复。
- `migrate-feature-branch` 支持用 `--repo` 指定工作树内已跟踪的组件。仅更新所选组件的一项登记，回执仍报告实际 Git 顶层。

### 使用条件

- 单项导入需在两个工作树的 Git 元数据目录中取得排他锁。源组件文件与两端索引保持不变。遇到不支持的共享索引布局时停止。
- 两项命令均为显式维护操作。普通写入仍以仓库根为准，原有顶层用法和状态版本 3 保持兼容，无需迁移。

## [12.4.0] — 2026-12-27

### 按变更验证项目约束

- 改写旧测试时复核原有检错能力。检查可变数据时确认期望值独立。对必须保留的数据，分别核实整体丢失与局部改写能否被检出。
- Build 因需求变更调整旧测试输入时，保留仍有效的检查，并在交付的回归测试中用原输入验证新预期。已运行的等效测试可复用。
- Plan、Build、Correctness 和 Review 沿实际调用链核对已确认的项目约束，区分故障期间的服务与恢复，复用仍适用的证据。无行为影响的文案沿用原检查。
- 两个规划入口均按 Plan 查找未列入索引的历史决定。超时改派示例分别检查新执行完成前后到达的旧回执，区分真实回执与人工注入。
- 执行者与主 Agent 核对实际触发、观察结果和检错判据。适用的反例逐项核实，摘要与输出冲突时先查原始断言，区分自测与独立补验。
- 修复 B01 交接演练漏判必要测试被过滤、偶数计算出错及同一输入先对后错的问题。统一处理 Git 换行转换，示例命令避免生成额外的字节码文件。
- 修复部分 Python 版本检查上下文路径时未捕获权限异常的问题。验收查询遇到权限错误时按约定返回退出码 2。

升级沿用原命令、状态格式和项目文件，无需迁移。复用既有验收结果时，关键检查若缺少适用的检错证据，须补验或说明缺口后再决定能否交付。

## [12.3.0] — 2026-12-23

### 任务交回后安排就绪工作

- 普通 Build 与 `/sdlc loop` 共用派工规则。上游集成并验收后，条件允许就从新的集成提交启动下游，不等无关任务结束。在途任务保留原工作树和负责人。
- 规划时区分真实前置、待证假设和互斥资源。实现时发现前提变化，交回调用路径、证据和影响范围。验证与评审核对旧证据能否沿用，并检查是否存在不必要的串行或遗漏的前置。
- 增加真实 Git 工作树和任务依赖变更的离线演练。

沿用 v12.2.0 的命令、阶段和 v3 状态格式，无需迁移。主 Agent 在宿主允许的时点判断下一步，无需后台服务。

## [12.2.0] — 2026-12-23

### 任务依赖调整与下游复核

- 新增 `revise-task-dependencies`。在同一 Feature 内先用 `--dry-run` 预览影响，再带预览标识和理由替换或清空任务依赖。写入前会重新核对快照，拒绝过期预览和循环依赖。
- 启动和完成任务前检查整条依赖链。重开上游时，已完成的下游退回待复核，独立任务保留进度。若下游仍在执行，先交还写权。原验证仍适用时可以沿用成果。
- `feature-projection` 和 `product-projection` 新增 `dependency_review`。旧任务图中的失效完成项会让 `next` 返回 Build。直接进入 Ship 也要在外部动作前检查活动任务。

沿用 v12.1.0 的状态格式，无需迁移。升级后若有任务退回复核，请先核对其前置条件和已有证据。

## [12.1.0] — 2026-12-23

### 并行开发与恢复

- 同一 Feature 下有多个可独立交付的 Task，且满足并行条件时，主 Agent 默认给每个任务分配独立的 Git worktree。单任务、已约定串行或无法安全隔离时沿用串行。
- 开工前核对实际分支、提交和依赖来源，分开可写依赖、构建产物和运行资源。逐项合入前同步最新集成提交并重验，最终从集成版本独立重建，按原始摘要核对产物。
- 集成中断后先核对 Git、Task 和验证记录。已经合入的改动只补缺失的检查和登记，避免重复合并。

### 其他调整

- 替换技术路线时追踪已验证、已实现未验和仍在计划中的能力。请求用户试用前，先自主复测受影响的真实入口，保留首开失败与重试成功的差异。验证和评审按风险检查组件组合、迟到回调和后续操作。

沿用 v12.0.0 的生命周期命令和状态格式。升级无需迁移，已有任务保留原工作目录。

## [12.0.0] — 2026-12-14

### 破坏性变更

- 普通初始化和写入要求使用唯一健康的 Git 工作树根状态。已有单根项目无需迁移，状态格式保持不变。旧组件或混合布局请先用 `discover` 核对归属，保全未提交记录并完成项目迁移。升级不会自动合并历史。仍需组件写入的项目可暂留 v11.2.0。

- 即使只修正根目录的分支登记，任一组件状态文件有未解决的索引冲突，或无法核实状态路径时，`migrate-feature-branch` 也会停止。请先解决冲突并核实目录归属。健康的混合布局仍可按指南在外部交接记录中保存决定和回执。

### 仓库与工作区

- 新增 `discover` 和 `check-write`。支持按完整 ID 定位记录，Backlog 和 Board 从仓库根定位。写入前检查工作树锁和未结清迁移，正文检查后仍需保持独占写权。
- 写正文和检查点前，使用 `check-write --path` 核对具体目标及父目录，防止通过链接写到仓库外。
- 主 Agent 默认复用登记分支、工作树和需求资料目录。调研、试验或验证结束时交接待清理资源，记录归属与释放条件。标记本身不授权删除。

## [11.2.0] — 2026-12-14

### 主 Agent 的路径判断

适用于 SDLC 编排中的方案验收、派工或续派，以及接收结果后继续推进的决策。主 Agent 对用户结果、工程投入和流程适用性负责：核对首个可观察结果与关键假设，在现有阶段、依赖和授权范围内选择安全且可验证的路径，区分推断、软件测试和真实观察。

当执行偏离预期，或局部检查改善但下一轮仍只准备工具时，及时对照验收目标检查新增证据、剩余工作的必要性和更短的安全路径，保留必要的安全、恢复、兼容性和正式验证。现有授权内调整路线；涉及重大用户决定或新增授权时遵循既有判断边界。

### 升级

从 11.1.0 升级无需迁移 `.sdlc-v1` 状态或重写历史文档；公共命令、生命周期阶段和状态格式不变，也没有新增强制工具。

## [11.1.0] — 2026-12-12

### 产品设计

收敛时逐项回读历轮反馈中仍有效的排除项，保留期限、对象和例外。未选的方案不自动算作排除项。先确认本期范围，再整理正式 PRD。规格引用「已确认的需求 → 范围外」，尚未确定的行为保留为未决问题。

### 研发交付

先检查结果是否依赖接口未声明的保证。局部修正已有充分依据时复用最小检查，说明核对结果或未运行时的预期。涉及依赖时，用符合接口约定的反例验证关键前提。信息不足以判断正确结果时，指出缺口和恢复条件，继续可独立交付的部分。

### 上下文读取与升级

按当前动作选读生命周期章节，复用已核实的材料。范围、风险或依赖变化时补读相关内容。既有项目的必读输入、原型召回、写入前核对和必要验证仍适用。

从 11.0.0 升级无需迁移 `.sdlc-v1` 或重写历史文档。公共命令、生命周期阶段和状态格式保持不变。

## [11.0.0] — 2026-12-12

### 产品设计

场景不清时，每轮先问一个关键问题。方向开放时，先展示多条路径，等用户反馈或明确委托后再比较取舍。需要验证时可用原型或最小实验。确认目标、核心路径、交付范围和排除项后，再写正式 PRD。

沿用现有产品上下文记录反馈、决策依据和下一待决项。新增多路径探索、双向钢人论证、最小实验、反向拆解和事实核查五份提示词原文。

### 研发交付

规划时在现有复用评估中比较更简单的方案，说明哪些假设会改变选型。实现前优先验证后续工作依赖的关键假设，评审时用实际证据核对选型和重评条件。

### 从 10.x 升级

新项目、方向开放的需求或实质改变原路径的修订，须在展开正式规格前确认收敛摘要。直接调用 Spec 或批量准备的流程也要先核对确认来源。缺少依据时保留捕获稿，暂不请求 ready 或安排研发任务。已有确认完整覆盖同一范围时可直接引用。

公共命令和状态格式保持不变，无需迁移 `.sdlc-v1` 或重写历史文档。

## [10.3.1] — 2026-12-11

恢复「苏格拉底式提问」模板的作者原文，移除混入的额外评审与推送指令。已与文章正文逐字节核对，并通过两轮需求访谈用例复测。

## [10.3.0] — 2026-12-11

### 产品设计新增三个可选模板

- 需求描述含糊时，使用「苏格拉底式提问」逐轮澄清目标、事实与假设。
- 已有方案受既定实现牵制时，使用「第一性原理」从目标和约束重新推导可行路径。
- 现有做法遇到瓶颈时，使用「跨领域借解」寻找其他领域的相似机制，并检查迁移条件。

三个模板在 `sdlc-product-design` 中按需引用，各自保留[作者发布的原文](https://mp.weixin.qq.com/s/NAdhdFrUq9-BKelqzqpwBQ)。例如，用户希望先弄清“究竟要解决哪个问题”时，可在需求澄清环节选用第一项。

## [10.2.0] — 2026-12-04

### Added

- 原型技能新增存量页面精修路径：优化已有项目的 UI、诊断存量页面哪里乱、直接改好已有页面按同一份方法说明分流，并给出关键屏交付约定。
- 随包新增 Unslop 方法快照，固定 `heydamir/unslop@620163ee`，含 LICENSE、SKILL.md 与诊断参考；提供 `status`、`check`、`update`、`list`、`show` 与 `bundle` 命令。上游脚本、媒体与安装说明不在纳入范围，随包材料保留作者署名、源链接与 CC BY 4.0。
- 与来源无关的快照校验、文件锁与原子写入抽到共享模块，Hallmark 目录改为复用；Hallmark 的主题索引、检索排序与既有命令职责不变。

### Fixed

- 共享快照读取不再因无效 UTF-8 或孤立转义代理项抛出未捕获异常：这类文件按无效快照处理，保留原字节并回退随包快照，刷新状态损坏时按过期处理。
- base64 下载预算按编码后的 JSON 信封计算，55 KiB 的 Hallmark 主题与 112 KiB 的 Unslop 文档不再因信封大于解码上限而失败；解码后的大小上限保持不变。
- 只读命令不再向已安装的插件目录写入 `__pycache__`；加载共享模块时临时关闭字节码缓存。
- 刷新在写入前统一核对目标是否被并发修改，上游内容未变时同样生效，不再只校验会覆盖的那条路径。
- 快照锁路径按命名缓存目录计算，快照为符号链接时锁仍留在该缓存目录内。
- 上游删除纳入清单内的文档时，`check` 报告有效方法内容已变化，不再与仅提交变化混为一谈。

## [10.1.0] — 2026-12-02

- Backlog 交付时标明需求捕获稿、已确认范围和待细化内容。Spec 在同一份产品文档中完善评审开篇，按需在用户旅程旁关联界面或原型，并说明如何验证会影响决策的假设。
- 产品设计明确本期受众与交付边界。Validate 核对开放前的承诺，Ship 记录实际交付的对象、范围和结果。完成约定的小范围发布后，按产品观察计划收集试用反馈，再决定是否扩大范围。
- 版本参考补充编号启用时机。未设对外编号的自营试点可用提交或构建标识追溯。
- 现有生命周期命令、状态格式和项目文件可直接沿用，无需数据迁移。

## [10.0.0] — 2026-12-01

- 隔离开发、测试验收和发布 smoke 收尾时，由主 Agent 汇总可释放的临时环境、mock 服务、测试数据等，说明释放影响，请用户选择释放或保留。等待答复期间保留资源；已有明确处置授权的按原决定执行。
- 升级准备：无人值守流程若需自动回收，请在任务中预先指定资源范围和处置方式。大型磁盘资产准备前要核对目标卷余量和并发峰值，无法确认时可降低并发、受控复用或暂停受影响的检查。现有命令和状态文件无需迁移。

## [9.0.0] — 2026-11-30

### 升级到 9.0.0

- 邀请用户试用或验收界面前，若有适用的已确认原型或设计，需从交付入口对照同一实装候选，并记录结果；已有同候选、同入口的可靠证据可复用。差异或缺证时暂缓该界面的邀请，仍展示已验证的真实增量并说明缺口。没有适用的已确认设计时沿用现有验证。
- 这一必要检查改变了适用界面的交接流程，因此升级主版本。生命周期 CLI、状态格式和已有项目文件不变，无需数据迁移。

### Added

- Ship 增加产品版本参考，说明三段号、试用渠道、SemVer 预发行后缀与多端制品的配对。

## [8.0.1] — 2026-11-25

- 重整 README，为 Claude Code 和 Codex 分别提供安装与首次使用示例。常见任务可从文档导航直达操作指南，场景编号和验收依据保留在维护者测试指南。
- 明确阶段执行者的验证与写入职责、`next` 的候选顺序，以及发布登记的前提。角色选择现在涵盖工作区中尚未跟踪的新文件。
- 更新维护入口、项目上下文与测试说明，归档旧看板设计和历史演练记录。从 8.0.0 升级无需迁移项目数据。

## [8.0.0] — 2026-11-21

### 升级到 8.0.0

- **已有项目无需迁移数据。** 生命周期 CLI、`state_version=3`、上下文指纹算法和 `.sdlc-v1/` 目录结构保持兼容。
- **在途工作继续沿用已约定的验收条件。** 下次进入产品设计、规格、规划或发布阶段时，核对已有证据是否覆盖该阶段新增的判断、证据与回执要求，补齐缺项。这些阶段要求的变化是本次升级主版本的原因。
- 原型审阅台按需使用。模拟结果可用于检查原型交互，真实产品、真人观察、跨机器交接和实际发布仍分别需要对应的证据。

### Added

- 增加可选的原型审阅控制台，支持场景、步骤、观察、等待和回看，并提供移动端与桌面示例；原型交接补充实际入口、复现步骤和交付依赖的记录方式。

### Changed

- 产品设计和规格阶段提前判断原型是否适用，记录制作、复用或跳过的依据；已有界面迭代沿用仍适用的已确认设计。
- 已授权工作按既有阶段持续推进。可可靠自验证的验收由 Agent 完成，确需真人观察时集中交接候选、步骤和待判断事项。
- 区分首次人工等待、验证失败和旧通过后的必要重验；多 Feature 各自关联验收项及共同集成缺口，跨会话复用仍适用的原始证据。
- 明确批准内容与指纹的核对、发布前交付版本及登记条件、中断后的逐操作回执检查，避免错误沿用通过结论或重复交付。
- 包含尚未单独发布的 7.3.1 需求首稿可读性改进。

### Fixed

- 修复未决发布回执的检查点清理条件，以及原型审阅面板的无效场景隔离、失败动作重复执行和桌面角色筛选问题。
- 修复拒绝证据和诊断处理中的重复读取、等待及副作用问题，确保观察结果不被日志转换改变。

## [7.3.1] — 2026-11-18

### Changed

- 捕获需求时，产品上下文首稿按 PRODUCT 模板中适用于需求捕获的章节、标题层级和顺序起草；在首稿标题之后、首个章节之前，用用户熟悉的说法概括本轮拟交付的内容、用户的主要操作、影响操作的关键约束和可观察的成功结果，按内容写成一句话或几条短条目，开篇涉及尚未确认的事项时注明待确认。

### Compatibility

- 不新增生命周期阶段、状态字段、命令或模板章节；已有 `.sdlc-v1/` 上下文与既有捕获清单无需迁移。

## [7.3.0] — 2026-11-18

### Changed

- 恢复已选 Feature 时先从其检查点定位下一动作，再按需核对现场；恢复规则统一在阶段协议 §6。
- 工程规划与评审按受影响的调用链检查模块职责和源码依赖，在现有设计与验收关联中说明接口、依赖注入及端口与适配器的取舍和检查方式。

### Compatibility

- 不新增状态字段或命令；现有阶段检查、授权、证据适用性和检查点格式继续适用，无需迁移状态。

## [7.2.0] — 2026-11-18

### Changed

- 先从实际入口验证主流程，再按风险选择必要边界和受支持变体。最终候选完成项目要求的完整回归。
- 覆盖率默认用于发现漏测。项目、Feature 或指定发布明确约定时，按适用阶段、范围和阈值判定。
- 专项测试由实际影响和项目要求决定。独立验证使用固定候选，必要的仓库修改由原实现者完成，仍适用的独立证据可复用。

### Compatibility

- 已约定的验收和发布要求继续适用。已有状态、命令和 `.sdlc-v1/` 无需迁移。

## [7.1.2] — 2026-11-18

### Changed

- 将 Codex 方案、规划、验收和独立评审职责的参考模型更新为 `gpt-6.2-sol / xhigh`，继续核验目标项目和实际运行时的模型与强度；已运行会话可能保留旧配置。

### Compatibility

- 不变更生命周期状态格式、现有记录或 Terra 职责；模型可用性和实际执行配置仍需分别核实。

## [7.1.1] — 2026-11-17

### Fixed

- 明确以已规划的完整交付单元派工，分析按待解决的决策合并，内部实现、测试、修正和候选准备由原执行者连续完成。
- 派单不得自行增加验收条件或环境矩阵；Plan 明确当前支持环境与代表性验证，局部修正按影响范围补验，保留独立 Validate/Review 和正式交付要求。

### Compatibility

- 收敛既有阶段内的派工与验证粒度，不新增生命周期阶段、CLI 或状态字段；现有 `.sdlc-v1/` 无需迁移。

## [7.1.0] — 版本变更清单

### Changed

- 集中说明 T3 在当前任务明确要求且宿主和授权允许时的有界进一步派工，保留逐层证据、原主 Agent 的唯一状态写入及 Desktop 默认路径。
- 扩展离线合同引用和冲突反例检查；静态检查不证明真实多层执行或 Desktop 运行行为。

## [7.0.1] — 版本变更清单

### Fixed

- 按宿主能力选择 T3 child 或 native 阶段路径，区分 host next、局部停止和 Goal 完成；保留独立验证、模型证据及单写者要求。
- 增加阶段合同形状反例和验证失败隔离场景；这些离线检查不证明真实宿主行为。

### Compatibility

- 此兼容修复未改变状态格式、严格模型证据合同或 Security 验收。

## [7.0.0] — 版本变更清单

### Added

- 新增 `security-scan` 验证方式和 Codex Security 适配；按风险选择验证范围，保留原生扫描证据、覆盖缺口和费用事实，review 复用适用结果。
- 需要使用 Codex Security 时，`/sdlc` 以只读探针检查执行机器的 CLI 候选；工具或必要配置缺失时提示安装/配置，不自动下载、登录或扫描。

### Compatibility and limits

- 生命周期 state、`record-validation` 接口和既有四类验证归因不变。只读探针不证明插件、版本、认证或真实扫描可用；必要扫描缺失不能记作通过。
- Codex Security 是可选供应商适配；实际模型、凭据、额度、CLI 版本及扫描行为必须在执行环境中另行核实。
- 安全敏感变更需按当前安全义务评估扫描范围，可能增加既有工作流的必要验证；因此按 major 版本准备，不需要迁移 lifecycle state。

## [6.0.0] — 2026-11-14

### Added

- 软件交付生命周期 §2 新增「项目级架构约束」共享方法：跨 Feature 长期架构规范的发现、提出、确认、阶段引用、冲突处理、例外与修订、检查边界、维护归属及证据适用性的唯一权威位置；具体规则条目仍属消费项目自己的 canonical 正文。
- README「与长期工程上下文协作」新增全局场景 `SCN-project-architecture`，导航建立/复用、阶段检查与例外/修订三段使用路径及其恢复边界。
- `validate-skills` 新增项目级架构约束引用与共享小节锚点防漏检查：覆盖入口技能、onboard、plan、build、validate、review、两个模板与 README，并用临时 fixture 验证删除必要引用或失效锚点的反例会被拒绝；`docs/testing.md` 纳入本地引用扫描。

### Changed

- 生命周期实现循环第 5 步明确为更新本 Feature 有长期价值的工程决定；需要成为项目级约束时转入共享 §2 的有界维护与确认流程，Feature 决定不自动升级为全项目规范。Build 的实现记录提示与 Plan/Review 的适用条目关联同步引用该边界。
- `docs/testing.md` 检查选择表新增项目级架构约束集成的文档契约走查行，复用 B02 未决选择边界与 B04A/B 证据适用性边界。

### Compatibility

- 公共 lifecycle CLI、`state_version=3`、`.sdlc-v1/` 结构、阶段协议与既有模板必填字段保持不变；本 ARCH 增量不新增顶层 skill、schema、hash、审批/事件运行时或 repo-context 硬依赖；既有验收指纹能力保留。阶段与模板只增加精确引用，不改变既有加载顺序或章节结构。文档契约走查是人工核对，不证明真实 Agent 行为、真人确认、跨 Feature 采用或债务改善。
- 适用项目级架构约束时，阶段输入和验收需要补足条目、确认来源与检查证据；存量缺规范项目仅按当前改动涉及的模块补齐并确认必要约束，依赖未决约束的工作等待确认。进行中的 Feature 按既有证据适用性规则判断是否需补验，不批量迁移历史文档或状态。这是 Plan、Build、Review 的必要验收义务变化，候选按 major 版本 6.0.0 准备；升级前核对适用条目、确认与检查证据，无需状态迁移。

## [5.4.0] — 2026-11-14

### Added

- 新增参数化 vibe test 离线执行器和 B01/B02 battery：冻结原始字节、运行参考／负例 oracle，收集合成结果，按任务与臂报告 Wilson/Newcombe 区间并比较可比快照。
- 提供受控宿主 Python API，绑定调用方核实的批准、原生 receipt、隔离、独立 scorer 与 judge；普通脚本不调用 MCP、模型或 lifecycle mutation。标准检查新增核心与 host stub 两组离线测试。

### Limits

- host 回调与 stub 测试不认证真实宿主隔离、路由或授权；当前 delegate 的 full-access 不能证明隐藏材料、网络及不可信 scorer 的隔离。真实 AC01/AC04 测量尚未执行，不据合成报告声称效果。
- 公共 lifecycle CLI、`state_version=3` 和 `.sdlc-v1/` 状态格式保持不变；真实实验须另核实能力与该批授权。

## [5.3.0] — 2026-11-14

### Added

- 四个验收点（`spec_ready`/`plan`/`validation`/`review`）在既有合法操作发生时，把该点实际引用的 product/engineering context 内容快照（SHA-256，`normalization: context-v1`）记入 state；归一化只排除指定生命周期元数据位置，其余内容字节敏感。
- 新增 `verify-acceptance` 只读查询：`--requirement-id`/`--feature-id` 互斥必选，`--point` 可选单点；返回 `{target_type, target_id, result, points}`，总体结果按 `stale` > `missing` > `match` 聚合，`stale` 退出码 1。查询零写入，不初始化缺失目录。
- `mark-requirement-ready` 与 `start-feature` 新增 `--refresh-acceptance`：主 Agent 重新获批后显式重记既有 `spec_ready`/`plan` 快照，不改变进度、Task 或 Feature 登记身份，不填补 missing 历史。
- 撤销一致性：validation 失败、review `changes_requested` 与 Task reopen 撤销通过记录时同步移除对应快照；重记 spec/plan 不清除下游快照，让后续核对仍能看到 stale。

### Compatibility

- `state_version` 保持 3，`acceptance` 是 Requirement/Feature 的可选新增字段：新工具可读不含该字段的旧 v3 state，旧记录不批量回填。旧版工具不保证读取含 `acceptance` 字段的新 state；跨机器消费指纹记录前须把工具同步到 5.3.0 或更高版本。指纹 `match` 只证明绑定内容自验收后未变，不替代测试执行、授权判断或代码 commit 绑定。消费入口见 README「状态命令」与 sdlc driver，详细说明见 lightweight-runtime「查询与恢复」。

## [5.2.0] — 2026-11-13

### Added

- 评审发现新增 `disposition` 处置词表：每条发现保留原字段并增加唯一 disposition（`preserves`/`settled`/`violates`/`novel-human`/`out-of-scope`），每类带判定语义与输出义务；与既有缺陷来源区分和计划与交付核对正交并存。
- 阶段协议新增 Judgment boundary 小节：枚举必须交人决定的四类选择（公共 API 对外行为、协议/版本兼容性、授权或 ownership 边界、真正主观的产品/交互/视觉方向），已有契约下的普通实现选择按批量推荐默认继续、只确认例外，必须问时一次一个决定问题；非收敛升级沿用 §5 既有停止/诊断/恢复纪律。
- sdlc-spec 完成条件新增持久规则写作人工清单：六个月测试加 R1–R5/R7 逐项检查，带正反例；不新增脚本，不补造来源未定义的 R6。

### Compatibility

- 公共 lifecycle CLI、`state_version=3`、既有发现字段、STOP results 与 `.sdlc-v1/` 结构保持不变：disposition 只是评审记录新增字段，非收敛升级仍走既有 `incomplete`/`blocked` 加 `unresolved_items`/`context_updates` 载体，不新增状态或结果字段。既有小节标题与锚点未变，各阶段到协议的引用保持可达。

## [5.1.0] — 2026-11-12

### Added

- 提供按需加载的 T3 Code MCP 阶段执行适配，沿用既有阶段协议。
- Backlog 增加只读存量代码审计来源，按九类视角形成有证据的发现，经核验和选择后回流既有 Requirement 流程。

### Changed

- 全套阶段技能使用同一运行时选择说明；明确选择 Claude 的派工直接由主 Agent 使用 T3 Code MCP 执行，无原生子 Agent 包装或本地驱动兼容路径。
- 新建或实质更新的工程方案记录规划基线、完成检查的期望结果及 Task 特有停止条件；派工和写入前复核相关输入，沿用既有失败历史与诊断规则。委托 brief 显式传递凭据脱敏和被审计内容信任边界，Review 核对范围、证据、实际 diff 与测试断言。

### Compatibility

- 默认原生路径、生命周期接口与独立验证/评审要求保持不变；外部执行需要当前任务的明确选择与适用授权。一次有界 Scratch 实测及未覆盖范围见 `docs/testing.md`。
- 不增加 lifecycle stage、CLI、状态字段、计划索引或运行时；历史上下文不批量迁移。进行中的工作在下一次实质重规划或执行前补足当前范围必需的基线、判据和停止条件；既有证据按实际覆盖判断适用性，不以补写文字使旧结果自动通过。

## [5.0.0] — 2026-11-10

### Changed

- 非简单架构工作检查已确认操作、例子和已有实现中的稳定机制与真实变化；适用时在规划、工程模板和评审中落实核心模型、共享执行、扩展边界及代表性验证。一次性修改保持简洁，不强制引入 DSL 或插件框架。

### Compatibility / Upgrade

- 这是流程与验收要求的变化：适用的新建或实质更新 Plan 及 Review 需要这些设计和证据，尚未完成的工作可能需要补充核心契约、共享执行或变体验证。无需批量改写已发布或历史上下文；进行中的工作按 [context-prose-and-evidence-applicability](skills/sdlc/references/stage-agent-protocol.md#context-prose-and-evidence-applicability) 判断已有证据是否仍覆盖当前要求，不能仅凭业务 commit 未变认定充分。
- 公共 lifecycle CLI、`state_version=3` 和 `.sdlc-v1/` 结构保持不变，无需状态迁移。
- 两个有界场景仅用于规划检查，未实现为产品；不据此声称所有项目的质量、token 消耗或性能得到改善。

## [4.3.3] — 2026-11-08

### Changed

- 明确跨轮评审、集成证据、工程验证风险和实际交付配置的检查；增加可复用的本地场景及确定性反例测试。
- 在 evolve 和测试索引中明确按行为影响选择场景、复用适用证据及模型批次授权；区分功能演练与性能比较，不自动增加模型调用。

### Compatibility

- 公共 lifecycle CLI、`state_version=3`、角色职责及 `.sdlc-v1/` 结构保持不变，无需迁移。
- 标准检查包含五组确定性测试；六题真实 Agent 功能演练的证据与局限见 `docs/testing.md`，没有模型性能、token 或成本改善结论。

## [4.3.2] — 2026-11-05

### Fixed

- Codex adapter 将 Build、独立 Validate 和已授权 Ship 的 Terra 模型映射从 `gpt-5.6-terra` 更新为 `gpt-6.1-terra`，保持 `xhigh`，并继续在派工前核对目标仓库的实际角色配置。

### Compatibility

- Sol/Terra 职责、独立验证与评审要求、公共 lifecycle CLI、`state_version=3` 和 `.sdlc-v1/` 结构保持不变，无需迁移。插件发布元数据同步为 `4.3.2`；本轮未进行模型性能或 token 消耗实测。

## [4.3.1] — 2026-11-04

### Fixed

- 在 Python 3.9 中加载和写入生命周期状态时接受 ISO 8601 基本时区偏移（`+0800`、`-0330`），同时保留原始时间戳文本和既有严格校验。

### Changed

- product-design、spec 和 plan 可按需使用调研上下文来记录复用决策、来源与证据范围；缺失的可选来源不会新增配置、认证或状态。
- 阶段协议为会启动验证资源的检查补充项目范围内的预检、归属、有限收尾、证据保留和最终状态核对说明。

### Compatibility

- 公共 lifecycle CLI、`state_version=3` 和 `.sdlc-v1/` 结构保持不变，无需迁移。调研来源与资源检查仅在适用时加载；插件发布元数据同步为 `4.3.1`。

## [4.3.0] — 2026-10-30

### Added

- `sdlc-prototype` 内置 Hallmark 风格目录：新的产品界面没有已确认视觉方向、或用户明确请求灵感时，可从 50 个离线主题中返回三个带官方预览、固定源码和 revision 的候选；中文 brief 通过独立本地 aliases 扩展。
- 随包标准库 helper 提供只读状态/检查、三主题召回、单主题读取及显式缓存或维护者目标的原子增量同步。首次推荐时，Agent 对无成功检查记录或距上次检查超过 24 小时的 workspace 缓存执行更新，报告主题增改删并复用未变 blob。同步保留上游 MIT LICENSE、blob hash 和 provenance，并在远程/校验/锁/写入失败时保留旧快照。

### Compatibility

- 不新增 lifecycle state、顶层 skill、全局样式、Hallmark runtime 或自动后台刷新。已确认的 `DESIGN.md` 和 prototype brief 继续是视觉决定的权威来源；目录更新不会静默替换现有选择。
- 公共 lifecycle CLI、`state_version=3` 和 `.sdlc-v1/` 结构保持不变，无需迁移。插件发布元数据同步为 `4.3.0`。

## [4.2.0] — 2026-10-25

### Changed

- 为合格的小项目默认优先增加 Backlog → Spec → Plan 的有界准备批次：仅返回尚未接受的连续阶段、仍逐块接受 canonical 结果并按原 CLI 顺序执行；部分失败或上游输入变化从首个未接受的受影响阶段恢复。
- 小项目优先由同一 Terra 完成一个完整 Task；早期真实增量可展示但不结束 Task。稳定项目索引、验证/旅程资产和交付证据按适用性复用。
- Codex adapter 明确 Sol/Terra 运行时映射、独立 Validate 与 Sol Review；角色卡仍仅提供专业检查视角。

### Compatibility

- 公共 lifecycle CLI、`state_version=3`、JSON/result schema 和 roles/modes 字典保持不变；无需迁移。插件发布元数据同步为 `4.2.0`，本轮模型性能实跑为 `NOT_RUN`。

## [4.1.1] — 2026-10-25

### Fixed

- 缩小小型 greenfield 上下文和 Task 的必要工作量；接口、规则和验收关联只维护一份权威定义，任务围绕最早可验证的真实增量组织。
- Onboard 区分事实与计划，Validate 按代码、配置、环境和验证用途复用有效证据；保留独立必要检查，避免重复运行同一完整测试集。
- 精简阶段交接与交付收尾，复用无歧义的结果和上下文引用；保持精确授权、写入边界和独立 Review，普通超时不触发替换或取消。

### Compatibility

- 保留 Sol/Terra 分工、`.sdlc-v1` 目录、`state_version=3`、现有 CLI/JSON/result schema 和生命周期状态；无需迁移，不新增 Issue 或运行时。
- 已完成规则审查、结构检查和既有回归；真实 CLI/UI 耗时尚未复测，不宣称已达到提速目标。

## [4.1.0] — 2026-10-24

### Changed

- 为小型 tracked Feature 补充紧凑 PRODUCT / ENGINEERING 填写与短交接示例；保留既有模板核心、阶段、验收和验证要求。
- 产品/规格阶段现在尽早提出有推荐和影响说明的实质产品选择，并记录明确委托的来源与实际采用项；候选原型支持定向反馈、版本和决定更新。
- 主 Agent 的简短进展从现有 state、上下文、Git 和实际证据生成；`board` 仍只是静态只读 HTML 快照。

### Compatibility

- 保持 Sol/Terra 分工、`state_version=3`、现有 CLI/JSON/result schema、生命周期图和 4.0.1 的恢复语义；不新增状态、进度文件或运行时。
- 本次完成规则与示例审查、现有回归及只读入口检查；未重跑真实宿主交互或端到端计时，不宣称已达到 10/40 分钟目标。

## [4.0.1] — 2026-10-23

### Fixed

- `set-task-status` 在保持既有错误码、退出码和成功输出的同时，为状态转换拒绝及写入结果未知情形提供可恢复的结构化 stderr 详情。
- 明确 `done → todo → in_progress` 的合法恢复步骤及重开 Task 对 validation、review 和 release 的影响；同步运行时、验证技能和 README，并补充写入后失败等回归测试。
- `state_version=3`、公共命令参数和状态结构保持不变，无需状态或数据迁移。

## [4.0.0] — 2026-10-22

### Changed（Breaking）

- 新建或实质调整的规划在既有实施阶段或用户故事条目中，必须明确最早可检验结果、对应实际或计划 Task，以及检查或复现方式；确实无独立增量时，必须记录实际依赖原因。

### Added

- 阶段协作协议明确：执行中可继续交流；主 Agent 在既有目标授权内验收、转换并连续推进；规划和构建优先展示有证据的最早真实增量。

### Changed

- ENGINEERING 模板将基础工作限制为各用户故事实际所需的前置条件；检查点用于验证当前增量，并在既有授权覆盖后续工作时继续执行。

### Compatibility

- 配置的 Sol/Terra 路由、`state_version=3`、公共 lifecycle CLI、`.sdlc-v1/` 状态与文件结构均保持不变，无需数据迁移。这些机器与结构兼容性不保留旧规划验收的兼容性。

### Upgrade

- 旧计划仅在进入本次新规划验收或实质更新时，按适用范围补充上述说明；无需批量重写历史上下文，也不新增字段、独立章节或工具门槛。新规划和后续交互继续使用既有上下文、Task 与阶段结构；后台交流能力受宿主 child、消息和异步能力限制，明确停止与外部授权仍然有效。

## [3.1.0] — 2026-10-21

### Added

- 内置 `sdlc-prototype`：随 sdlc-pilot 分发可交互产品原型方法、客户端和管理平台参考及共享状态示例，无需单独安装外部原型技能。

### Changed

- `/sdlc` 在首次 UI/交互设计没有充分 confirmed baseline 时默认选择原型方法；信息架构、导航、核心旅程、角色、状态反馈或跨端联动发生实质变化时，只迭代受影响范围。明确跳过、充分复用、后端、普通实现、文案和小样式不强制原型。
- `sdlc-prototype` 仍可独立创建、分析或迭代原型；已跟踪工作遵循当前 stage、brief 与产物目录，原型证据不替代生产验证。

### Migration

- 此前独立使用 `product-prototype` 的工作流改用包内 `sdlc-prototype`；本包不提供旧名称兼容入口，临时业务测试 demo 不随技能包分发。插件身份为 `sdlc-pilot:sdlc-prototype`。

## [3.0.0] — 2026-10-17

### Changed（Breaking）

- 新建或实质更新 PRODUCT/ENGINEERING 上下文时，按 CodexSpec 原始模板保留核心章节、章节顺序及必填/条件可选区分，替代此前完全可选的起草结构。简单需求可简写适用内容；条件可选设计仅在适用时保留。

### Changed

- PRODUCT 按 requirements → detailed spec，ENGINEERING 按 design → detailed plan → detailed tasks 译配，保留原始 Markdown 的标题层次、列表、字段、场景编号和原有表格；PROJECT、派工 TASK、CHECKPOINT 完善中文填写说明，仍保留 SDLC 原生协议。
- 产品结果观察计划集中在 PRODUCT；ENGINEERING 与交付阶段引用该计划，记录技术准备、实际结果和证据缺口，避免重复维护指标、窗口和负责人。
- 产品与工程阶段增加按需图示对齐约定：在既有章节用 Mermaid 辅助解释复杂流程、状态与交互，关联场景并在实现和评审时核对一致性；保留文字表达与现有工具降级，不新增审批、状态或强制绘图要求。

### Upgrade

- 本次主版本变化针对新建和实质更新上下文的编写约定；旧文档无需批量迁移，在下一次实质更新时按适用模板整理。旧产品上下文未采用逐条状态时，可继续以明确用户确认或可追溯已确认来源识别仍有效的要求。
- `state_version=3`、公共 CLI、`.sdlc-v1/` 与 context 路径、验证/评审/发布的实现 commit 规则均保持不变，无需状态或数据迁移。
- 模板仍为五份；普通小型、局部、可逆修改沿用现有直接处理路由，不因模板存在而自动创建完整生命周期。

## [2.1.0] — 2026-10-17

### Added

- `migrate-feature-branch` 为开放 Feature 提供受控的开发分支登记修正：验证实际 worktree、显式本地 branch 和完整 HEAD，
  保留 Task 与交付证据，并在原子替换后失败时要求只读恢复。

### Compatibility

- `state_version=3`、既有 lifecycle 命令与 validation/review/release 的实现 commit 规则保持不变；新增命令不会 checkout
  代码、自动编辑工程上下文或改变现有查询的 branch 要求。
- `.sdlc-v1/` 与现有 context 路径保持不变，无需状态迁移；模板按需使用，不新增独立报告或强制审批步骤。

### Documentation

- 五份上下文与派工模板统一为中文说明、细分章节和可见填写提示；新增 PRODUCT / ENGINEERING 起草模板，简单任务仍可简写，保留既有协议字段与检查点结构。
- 明确验收条件与验证证据的条件式对应，以及批量反馈、返修和 Web 批注的核实与记录纪律；简单任务继续使用现有简洁记录。
- 统一当前文档中的验收条件、规划阶段和当前有效方案用语，保留既有字段、命令和历史格式名称。
- 明确 `supersedes` 只替代实质变更的派工说明；普通修正使用简短反馈，详细要求和证据继续引用既有上下文章节。
- 吸收 CodexSpec 的轻量产品决定来源、工程设计取舍和评审输入方法：当前产品决定可追溯确认来源，工程上下文保持一个当前有效方案，评审使用已确认 artifact、原始事实和既有验证引用；不新增状态、报告或运行时。
- 明确 `.sdlc-v1` 上下文文字的语义变化不由 lifecycle CLI 自动失效验证；主 Agent 需按当前要求和已记录证据重新判断适用性。
- 刷新当前规范索引、Onboard 项目上下文示例和框架蒸馏来源；标明开发分支登记迁移从 2.1.0 起发布。
- 旧设计和吸收审计标明历史范围；看板文档记录当前只读卡片实现，保留旧视觉方案而不将其宣称为已实现能力。
- 明确普通等待超时应继续等待原子 Agent；仅在实际运行时重启或连接异常时核对运行树，避免超时触发错误恢复。

## [2.0.0] — 2026-10-07

### Changed（Breaking）

- `e2e:Web` 强制使用 tester-army/e2e 的 CLI runner 与 Web engine 执行已提交旅程测试；
  `e2e:App` 强制使用 Maestro CLI 执行已提交的 Flow 及引用资产。已有浏览器 / 移动套件仍可补充检查，不能替代对应的必要验证。
- Onboard 记录入口、测试资产、环境与准备缺口；Plan / Build 准备业务断言、fixture、模型预算、缓存和产物归档。
  Validate 独立执行当前集成 commit 的测试，Web 显式使用只读缓存，不修改测试、录制或忽略规则来获得通过。
- 用户可见改动维护唯一全局 usage 入口，引用故事与权威参数来源；Validate 按文档实际操作，Review 核对文档、参数与结果，
  Ship 核对目标版本的可用条件。明确合成 / 局部范围，不能外推为 live、部署或真人试用通过。

### Fixed

- Web 核对被测构建来源、必要旅程覆盖和本次报告；测试启动前失败或零用例时不能沿用旧通过报告。
  重跑保留失败证据，区分业务缺陷、模型 / 环境受阻及证据不足；strict 缓存不等于零模型调用。
- E2E 失败恢复按归因选择环境处理、补证据或 Build 修复，不因缺少设备 / 配额等环境问题无条件重做实现。
- evolve 检查未跟踪文件与远端已发布内容，补充行为审查和版本一致性要求，发布后确认远端 tag / Release；
  不将结构检查或发布准备宣称为实际行为验证或完成发布。
- evolve 的结构改动使用既有完整 SDLC；版本 ≥1 时兼容修复 / 新能力分别使用 patch / minor，破坏兼容性使用 major，
  与仓库维护契约保持一致，不新增 evolve 状态或流程。

### Upgrade

- Web 工程在 Build 固定框架 / engine 依赖与 lockfile，准备配置、旅程测试、fixture 和 `.gitignore`；
  使用模型时明确 provider、凭据来源与预算，必要时接入既有 CI。App 工程准备 Maestro、被测构建、设备与 Flow。
- 测试资产留在工程中，报告 / 截图 / trace / 临时会话不纳入 Git；共享回放按测试资产审查。
  更新 `project.md` 的验证入口与资产 / 归档位置，必要业务结果使用确定性断言；能力或证据缺失时保持未通过。
- 本次 major 表示验收流程兼容性变化；lifecycle CLI、`state_version=3` 与 `.sdlc-v1/` 结构不变，无需状态迁移。
  继承 1.9.0 的可选 Impeccable 集成，不自动安装框架、调用模型或修改目标工程。

## [1.9.0] — 2026-10-07

### Added

- `design` 角色可按需接入已安装的 Impeccable 方法；产品阶段的页面、组件、表单、导航、状态、响应式、无障碍或视觉方向需求，
  即使尚无代码 diff 也会选择设计视角并形成可验证的体验约束。

### Compatibility

- Impeccable 未安装时，每个目标项目会话只提醒一次并继续现有设计、组件库和 E2E 流程；不新增 lifecycle CLI、state schema、
  运行时依赖或自动安装/授权。validate/review 对实现保持只读，必要验证要求不因该可选能力缺失而豁免。

## [1.8.1] — 2026-10-04

### Changed

- 连续两次未满足验收条件且没有新的、可复现的因果定位证据，或连续两轮在输入不变、没有新发现和非必要检查下重复派工、评审或重测时，先停止盲目修改与重复派工。交付段按同一问题和验收目标界定；失败历史与一次诊断额度跨 Plan 更新、`supersedes`、重命名、拆分、替换执行者和恢复工作保留，不能借此重新获得诊断。
- 主 Agent 仅可在既有授权内进行一次有可证伪假设、有限最小区分实验、明确有限时间上限和副作用边界的诊断。只有实际观察到并可复现、且排除候选原因的证据，才更新有效 Plan 的方案、执行或验证策略，并向同一执行者发送完整 `supersedes` brief；日志或 Plan 文案本身不构成证据。公共 CLI、`state_version=3` 和生命周期 schema 不变。

## [1.8.0] — 2026-09-15

### Changed

- 阶段编排唯一收敛到 `stage-agent-protocol.md`：主 Agent 先确定范围、接口和验收，默认串行派发一个实际执行子 Agent，
  统一完成集成验收和 lifecycle mutation。子 Agent 只返回 `awaiting_acceptance`、`incomplete` 或 `blocked`，不自行写 state；
  额外层级或并行必须先有明确理由、边界和汇总点。
- 派工前先确定跨层接口与恢复行为。完整 brief 现在包含允许的 lifecycle transition、当前 CLI `--help` 中的长参数和固定的
  `--repo`；主 Agent 拒绝越阶段、缺参或未知参请求而不修改 state。发生实质范围或接口变化时，使用完整的 `supersedes` brief。
- Plan 只保存当前方案、Task 边界、接口、依赖和验收策略。按需使用每个 Feature 一份的 checkpoint 进行暂停、跨会话恢复或
  执行环境变更；恢复时先核对 branch、HEAD 和 workspace，版本不一致时重新判断证据。checkpoint 不增加 lifecycle state。
- 同一执行者负责实现、必要测试和修正；结果必须带实际命令与 exit 结果、revision、workspace 状态和未解项。两轮未验收后先诊断合同或环境；
  两轮尝试既无验收进展也无新定位证据，或两轮无依据重复派工、评审、检查，则停止当前交付段，保留代码和恢复记录，等待用户明确指示后再继续。

### Documentation

- README 说明主/子职责、fallback、结果状态、按需 checkpoint、证据复用和结构检查边界；新增可复现的跨模块编排演练，区分实际 fixture
  证据和书面情景。

### Compatibility

- 继续使用原生运行时工具、`state_version=3`、现有公共 CLI 和 Git/Markdown 上下文；无需 schema 迁移，也不新增事件服务、消息服务、
  本地结果存储或行为评估运行时。

## [1.7.1] — 2026-09-13

### Fixed

- 将旧 PR #5 的有效规则迁移到当前验证流程：询问前定向查找相关资料，区分实现/验收失败、环境阻塞与证据不足，避免无依据返工。
- 归因和脱敏环境证据保存在现有工程上下文；必要重验未通过时失效旧通过记录，保留 lifecycle schema 与授权边界。

## [1.7.0] — 2026-09-13

### Added

- 状态查询只读且不初始化生命周期；未跟踪的小型局部可逆修改可直接执行并做必要验证。明确完整流程、已有跟踪任务及跨端、协议、持久化或并发恢复风险仍保留 SDLC 阶段。

### Changed

- 阶段内自主完成实现与验证，集中反馈；减少无新增信息的消息和状态查询，默认使用 60 秒可中断等待。
- 独立 Feature 使用精简上下文，同阶段修正复用 agent；只在相关代码、配置与环境一致且证据完整时复用验证结果。
- 已授权连续完成的工作不新增阶段审批；状态唯一写入者、必要验证、独立评审及版本一致性要求保持不变。公共命令与状态 schema 无变化，无需迁移。

## [1.6.0] — 2026-09-05

### Added

- `sdlc-review` 每次检查本次 diff 中的重复实现、不必要抽象及冗余配置或依赖；建议必须给出删除依据或候选实现证据、行为与工程约束保持依据及验证方式。

### Changed

- 工程债发现与现有角色结论统一去重和分级；普通简化作为建议，有据的保留或延期记录理由与重访条件，采纳后的业务代码修改仍需重新 build、validate、review。
- README 补充使用说明，蒸馏源地图记录 Ponytail 的借鉴范围与取舍。公共命令、状态 schema 与运行时依赖保持不变，无需迁移。

## [1.5.0] — 2026-08-26

### Added

- 新增统一的阶段子 Agent 协议：主 Agent 基于 `next` 派发单个阶段、验证 artifact 与命令证据、再执行有序 lifecycle 请求；阶段 Agent 不写 state。

### Changed

- driver、阶段 skill、Codex adapter、Task 模板和 build loop 统一采用编排模式；review 优先使用独立新 Agent，缺少子 Agent 能力时明确串行 fallback。
- plan/build 的发现按产品、Feature 和目标项目长期上下文分流；只有明确跨项目的通用改进才提议 `/sdlc evolve`。没有引入新的 runtime、事件账本、行为 Eval 或自动 retrospective。
- 主 Agent 现在从 lifecycle CLI help 生成允许的 transition 参数契约，并在执行前拒绝 operation、必填参数或未知参数不匹配的阶段结果。

## [1.4.0] — 2026-08-26

### Added

- 软件交付生命周期新增受 Karpathy 指南启发并自包含的执行纪律：显式关键假设、按风险处理歧义、选择最简单的充分方案、精准控制 diff，并以可验证证据声明完成。

### Changed

- `sdlc-plan`、`sdlc-build` 与 `sdlc-review` 分别将执行纪律落实为规划记录、实现检查和 scope drift 评审；`sdlc-software-delivery` 作为阶段入口引用 canonical 生命周期定义。

## [1.3.0] — 2026-08-24

### Added

- `sdlc-plan` 新增编码前复用评估：依次检查现有代码、当前依赖和官方维护方案，必要时再比较外部候选；研发上下文记录复用、扩展、引入依赖或自研的决定。

### Changed

- `sdlc-build` 对新规划的非简单 Feature 检查复用决定，避免在实现阶段临时引入框架；小型局部修改允许记录不适用，不增加生命周期状态或新的顶层 skill。

## [1.2.0] — 2026-08-20

### Added

- 新增 `revise-requirement` 与 `cancel-requirement`：允许长期 backlog 在进入
  交付前安全调整依赖、优先级或保留取消历史，不再需要手改 `state.json`；
  活动依赖方存在时拒绝取消。
- 新增 `retract-release` 纠错命令：当历史记录把主分支合并或发布准备误写为
  `released` 时，要求给出原因并将 Feature 恢复为 `reviewed`、Requirement
  恢复为 `validated`；验证和评审证据保持不变，长篇原因留在工程上下文和
  Git 纠正提交中。

### Changed

- 明确 `record-release` 只用于声明发布目标及该目标要求的 smoke、约定观测
  成功；发布目标可以是源码分发或环境部署，合入主分支本身不是发布，失败
  发布也不得先记录成功再撤回。

## [1.1.0] — 2026-08-17

### Added

- `sdlc-onboard` 现在可选地读取当前 commit 对齐的 repo-context 索引、根/作用域 `AGENTS.md` 和其中的 canonical 文档路径；repo-context 缺失、过期或不可解析时继续源码扫描，不产生运行时依赖。
- 产品上下文新增长期方向来源、预期结果、指标/不可观测原因、观察窗口与反馈回流；工程上下文和 ship 阶段新增发布后效果观察、负责人、时间窗口及新 Requirement 路径。

### Changed

- 明确生命周期 context 与长期工程文档的所有权：当前 Requirement/Feature 记录保留在 `.sdlc-v1/context/`，`project.md` 只索引长期上下文。
- 明确 repo-context、`AGENTS.md` 和长期文档的任何改动都不享有 validation 后豁免；必须在 validation 前完成，或单列维护 Requirement/重新验证。

## [1.0.0] — 2026-08-10

### Changed

- SDLC 收敛为一条轻量主线：阶段 skill + 角色卡 + `.sdlc-v1/context/*.md` 产品/工程上下文 + Git-tracked `.sdlc-v1/state.json`。
- lightweight state schema 升为 `state_version=3`；Requirement/Feature 必须分别绑定仓库内产品/工程 context Markdown。
- Requirement、Feature、Task、validation、review 和 release 共用一个可读状态文件；Git 负责跨 clone 传输、冲突处理与历史。validation 前 state 必须已 tracked 且无 unmerged entry。
- 新增确定性的公开 `next` 查询；backlog/board 收敛为只读 `readyqueue/coverage/lint/tree/board` 投影。
- `init` 会识别仍安装在目标仓库中的旧 sdlc-pilot copied hooks，报告准确目录并要求人工清理，不自动覆盖团队 hooks。
- `scripts/validate-skills` 改为快速结构/frontmatter/引用检查，并只运行 lifecycle state、backlog/board 和 contrast 三组小测试。

### Removed（Breaking）

- 删除独立控制分支、本机持久化事件记录、内容寻址合同、审批/权限配置、Policy/Obligation、typed attestation、receipt 和 replay 实现。
- 删除 preview/shadow、skill baseline/candidate/live evaluator，以及对应 fixture、评估集和回归测试。
- 删除固定 0.19.2 runbook、lifecycle profile、自动迁移和兼容 adapter；旧命令不再有运行时实现。
- 删除 SDLC Git hook/guard 的安装模板和持续运行时检查；只在 `init` 时一次性识别 0.x 遗留副本，避免它继续改写旧状态。代码提交仍使用项目自己的 Git hooks、测试和 review 规则。

### Upgrade

- 不自动转换或删除旧 `.sdlc/`、`.sdlc-control/` 等历史文件。人工把仍有价值的需求、设计和决策整理到
  `.sdlc-v1/context/*.md`，按 `init` 报告清理旧 copied hooks，再重新建立 Requirement → Feature 关联。
- 这是一次有意的主版本断代；0.x 以下条目作为历史记录保留，不代表 1.0 仍提供相应命令或协议。

## [0.21.0] — 2026-08-08

### Added
- 新增项目级 `.sdlc/lifecycle.json`：新项目第一次进入 SDLC 时默认固定 `dual-lifecycle-v1`，并将普通入口路由到产品设计/软件交付 canonical 生命周期。
- 新增 `scripts/lifecycle_profile.py` 与 `/sdlc migrate` 契约。历史项目必须显式选择 `legacy-0.19.2` 或 dual；选择 dual 覆盖既有 artifact 时需要额外确认，迁移不转换状态、合同或证据。
- ProductContract 现可用内容寻址组件承载 `DEC-*` 产品判断、`DEF-*` 暂缓项和 `EXP-*` 体验定义；已存在的 v1 contract 仍可校验。

### Changed
- 普通 `/sdlc`、`intake`、`deliver`、`next` 及 legacy stage 入口现在以 lifecycle profile 为唯一选择依据；无 profile 的既有 legacy、preview、control 或 dual ledger artifact 一律返回 `migration-required`，不再通过文件存在性猜测运行时。
- canonical Evidence runner 现支持 DeliveryPlan 固定的 TDD、static-check、contract-check 与 visual-regression 命令；typed attestation 仍不能替代可执行证据。

## [0.20.1] — 2026-08-08

### Fixed
- 产品设计对齐现在只对会改变产品定位、V1 范围、职责边界或风险接受范围的问题逐题澄清；核心边界稳定后，批量给出推荐默认值并只让用户纠正例外。
- 明确 ProductContract、项目领域评估规格和 EngineeringSpec 的问题归属，避免把企业特定阈值或工程实现细节变成连续产品单选。
- 已接受的同一动作不再重复确认；正式 Approval 仍按 typed record 与授权规则处理。

## [0.20.0] — 2026-08-05

### Added
- 新增双生命周期运行时：`sdlc-product-design` 负责 BDD 与战略 DDD 的产品定义/产品契约；`sdlc-software-delivery` 负责 SDD、TDD、工程规格、交付计划与交付。
- 新增结构化的 `ProductDefinition`、`ProductContract`、`EngineeringSpec`、`DeliveryPlan`、`Evidence`、`ReviewRecord` 与 `ChangeRequest`，以不可变内容寻址记录、权限配置和账本追溯衔接生命周期。
- 新增 policy compiler、context/obligation manifest、交付计划编译器、证据执行器和评审证明；TDD 命令须由已批准 Delivery Plan 固定并生成可核验回执。
- 新增 preview 与 `dual-lifecycle-v1` 显式启用路径；产品侧维护需求树和产品契约，研发侧维护 Feature、Task、证据、评审与发布状态。

### Changed
- `/sdlc` 改为兼容路由器：普通入口维持 `0.19.2` 既有行为；新产品设计和研发交付流程按需加载，避免一次加载整套流程上下文。
- legacy 流程改为从 `0.19.2` 已固定 Git 对象读取并校验字节摘要；旧流程兼容性与新流程行为评估均纳入回归测试。

## [0.19.2] — 2026-08-04

### Fixed
- control 看板的 `ready` 数量现在复用权威 claim-aware ready-queue；已被 active Feature 领取的需求叶不再继续显示为可领取。

## [0.19.1] — 2026-08-04

### Fixed
- `/sdlc intake` 与 `decompose-request` 现在把需求叶的多行描述和验收线索保存在 Markdown 正文，不再把 `body` 写进 strict flat frontmatter；非字符串正文会在写入前被拒绝。
- 正文持久化回归测试已接入 `scripts/validate-skills` 的标准提交检查。

## [0.19.0] — 2026-08-04

### Added
- 新增 `/sdlc intake` 与 `/sdlc deliver`：需求捕获/拆解和 ready requirement 领取分离；`/sdlc` 保持智能恢复与路由。
- 新增长期 `sdlc-control` 分支协议及 strict schema v1，追踪 request→requirement→claim→Feature→Task→evidence，并用 fast-forward push 竞争保证跨 clone 唯一领取。
- 新增 Feature/Task 分支绑定、Task readiness/状态机、write set/interface/runtime 并行资格、每 Feature 最多 3 个活动 Task 分支与 serial 回退。
- 新增 immutable evidence 与 freshness：记录 resulting integration SHA，Task/Feature 验证必须精确匹配被测试 HEAD。
- 新增 TASK worktree identity、control-aware Git hooks、任务/分支/evidence 看板追踪链与行为测试。

### Changed
- 批准后的 `plan.md` 改为不可变基线；动态进度迁移到 control Task records。
- `validated`/`shipped` 不再由 STATE stage 推导，分别由当前 HEAD feature evidence 与 release/retire 事务产生。
- 无 control 数据的项目保持 legacy 行为，不自动迁移。

## [0.18.1] — 2026-06-26

### Changed
- **`contrast_check.py`：前缀归一匹配 + 大集用法纪律**（happycompany 真实生产前端评估暴露后回灌；完整 `/sdlc` dogfood）：
  - **前缀归一**：新增 `resolve_token()`——注释里写短名 `text-primary` 自动匹配唯一的 `--color-text-primary`（精确名优先；后缀唯一匹配；歧义/零匹配返回 None 不猜）。解决"token 带公共前缀时注释要写冗长全名、写短名静默失效（0 pairs）"。
  - **不静默吞**：override 名归一失败 → `info` finding（"未匹配到 token，该对未检查"），避免短名拼错却以为检查过了。
  - **文档纪律**：`design` 角色卡接入说明补——大 token 集（生产前端几十个 token）裸启发式是笛卡尔积、噪声淹没信号（实测 176 对/109 噪声 → 注释收窄到 3 真问题），务必注释收窄；带公共前缀可用短名。
  - 范围：经判定改 `contrast_check.py` 代码（行为变更）超出 evolve append-only，走完整 `/sdlc`（非 evolve 轻量路）。36 测试全绿（新增 8 前缀归一用例）。

## [0.18.0] — 2026-06-26

### Added
- **`scripts/contrast_check.py` —— 静态 WCAG 对比度校验 DESIGN.md（纯 stdlib，无第三方依赖）**（完整 `/sdlc` dogfood：spec→plan→build(TDD)→validate→review→ship；改进 2，承接 0.17.1 的 design.md 哲学注入）：
  - **把 design 角色卡的颜色对比度检查从 B 腿 `[render]`（需浏览器）降为 A 腿 `[diff]`（静态解析）**。解析 DESIGN.md 的 `:root{}` CSS 变量 + markdown 表格语义色 → 启发式跨类配对（fg/either × bg，可被 `<!-- contrast: ink on bg -->` 注释覆盖收窄）→ WCAG 2.1 相对亮度算对比度 → 标 < AA 4.5:1 的组合。
  - **定位 = 确定性 advisory（info/warning），非强制必要条件**：默认 exit 0；`--strict` 才在低对比时 exit 1。不打乱 design 卡"以 DESIGN.md 为准、无则退回通用原则"的二值语义。
  - **诚实门**：oklch/lab/hsl 等 stdlib 无法精确转 sRGB 的色彩空间，跳过并标 `skipped: unsupported-color-space`，不假装算过。
  - 接入 `design` 角色卡检查清单 A + validate-mode playbook A 腿（防孤儿）；配套 `scripts/test_contrast_check.py`（28 用例：算法/配对/解析/负路径/CLI 全绿）。
  - **复审依据**：经 doubt-driven 复审否决官方 `@google/design.md` CLI（alpha 格式 + node_modules 供应链不入放行路径；官方 lint 对本族「散文 + `:root` CSS 变量」DESIGN.md 覆盖=0、对比度规则只看 `components.{bg,text}` 配对看不见我们的语义色）。自研脚本确定性、可离线、覆盖真实数据结构。

## [0.17.1] — 2026-06-26

### Changed
- **DESIGN.md 撰写纪律：注入两条设计哲学**（蒸馏自 google-labs/design.md PHILOSOPHY，调研 + doubt-driven 复审后落地；append-only 小改走 `/sdlc evolve`）：
  - `sdlc-spec §2.6b` + `design` 角色卡 spec 介入行新增 **"具体参照物 > 形容词堆砌"**（用"1970 年代研究生讲义"式具体参照物锚定风格，胜过"modern/clean/premium"——参照物描述一个点、形容词描述一个区域，负约束随参照物自带）与 **"散文为主、token 为辅"**（token 是校准 context 不是渲染指令）。与既有"禁 clean minimal 空话"+ §2 gray-area 具体化同源、互相强化。
  - **未**引入官方 `@google/design.md` CLI（复审证据：alpha 格式 + node_modules 供应链不宜绑入放行路径；官方 lint 对本族 DESIGN.md「纯散文 + `:root` CSS 变量」结构覆盖=0）。自研轻量 WCAG 对比度校验作为独立结构性改动，走完整 `/sdlc`，不在本次。

## [0.17.0] — 2026-06-26

### Added
- **`references/build-loop.md` + driver `/sdlc loop` 子命令 —— 测试驱动的自治特性循环(子系统 B)**(完整 `/sdlc` dogfood 落地;设计 `docs/specs/2026-06-26-sdlc-loop-design.md`)。兑现 `sdlc-backlog` 早标注的"ready-queue → 喂给未来的 sdlc-loop":
  - **形态**:meta 子命令(同 evolve/next,**不新增 skill、不进 STATE 枚举、零契约改动**),只**编排**既有 8 阶段,不重写任一阶段纪律。
  - **主循环**:从 ready-queue(`backlog.py readyqueue`)取就绪叶 → 逐叶跑 spec→plan→build(RGR)→validate→review→ship → Retire 退场 → 取下一片,直到队列干。**内核 TDD**:测试=ground truth(Anthropic building-effective-agents)。
  - **converge oracle(本特性新增核心)**:阶段间判"该叶**真做完没**"=测试全绿 + 满足 spec Done Criteria + review PASS;没做完把缺口 append 回 build,不误判完成。空队列=全局收敛 done。
  - **不绕硬门**(review / 安全 open=0 / 覆盖率照旧)、**串行取叶**(单写 STATE 防竞态)、**可恢复**(状态全在 STATE + 叶 status + 任务 `[X]`,崩了重进续接)、**停止条件**(队列干 / max-iter / blocker / 漂移)、**可移植**(text_mode + 纯文件,Codex 也能跑)。
  - `build-loop.md` **§E 已蒸馏 5 条权威 agent-loop 先进思路**(经 6 次 `/sdlc evolve` 式 append-only 提交逐条落地,每条 `distilled-from` 溯源):**E1** 每圈复述 Done Criteria(Manus context-engineering)· **E2** 失败先写教训下轮先读(Reflexion)· **E3** converge 自生成边界测试强化 oracle(AlphaCodium flow-engineering)· **E4** 可选外脑交叉验证(evaluator-optimizer,**写成原则非代码**,机会型调 Codex/claude 只读复核,永不卡 loop)· **E5** 停止+ground-truth 收紧(Anthropic)。
- 纯 additive + 一新 playbook;driver/CLAUDE/README 引用无孤儿;`validate-skills` PASS;经 Codex 只读外脑两轮评审(v1 修 6 项 + 终审)。

## [0.16.2] — 2026-06-24

### Added
- **`collaboration-discipline.md` §5.4 监督式多-agent build loop**（dogfood 实战蒸馏 `session:portal-auth-multiagent-loop-2026-06-24`，跨两仓统一认证集成）——把 §5 的并行协作纪律强化到"**后台/自治 agent 中途问不了人**"的形态，additive 补两条 + 一道闸：
  - **loop 形状**：串行冻决策+冻契约（人在环，对抗式审）→ 并行后台 build agent（每 track 一 worktree、各自绿）→ 主循环跑一次集成 SDLC 收敛；**不是"撒 N 个 agent 各跑完整 SDLC"**。
  - **前置再收紧（补 §5.1）**：自治 agent 无人工通道 → 冻死的不只是接口契约、而是**所有会让 agent 现场拍板的决策**；简报必含"契约/边界外受阻→停下回报，不要猜"（把"猜"改成"停"）；真栈并行 agent 各自自举隔离环境。
  - **收敛再加闸（补 §5.3）**：★**冻结的契约只保证"形状"不保证"解读"**——并行 track 对同一边界的解读漂移（路径 normalize/字段顺序/canonical 串/空 body hash）**per-track 单测看不见**（各测各的假设全绿、整链路 100% 401 flow-dead）；故必过一道**跨 track 集成闸**（独立评审者喂两端真实接线、或穿缝 e2e），且对抗式迭代到收敛。
- 纯 additive 内容补充（只动既有卡 + 溯源 frontmatter）；`validate-skills` PASS。

## [0.16.1] — 2026-06-23

### Fixed
- **pre-push hook 误拦合法的退场+合并收尾**（0.16.0 dogfood 实测发现）：`references/templates/hooks/pre-push` 两处把正常 SDLC 收尾误判为"没走流程/评审后改代码"——
  - **无 STATE.md**（retire 清栈后的合法状态）原直接拦截 → 现先看 `.sdlc/archive/` 是否非空（有退场记录=走过 SDLC）→ 放行；archive 也空才判"从没走 SDLC"拦。
  - **HEAD 移过 `reviewed-head`**（retire 归档提交 + merge 必然推进 HEAD）原判"评审后又改代码" → 现看 `reviewed-head..HEAD` 间**非 `.sdlc/` 的代码**是否真有改动（`git diff -- . ':(exclude).sdlc'`），仅 .sdlc bookkeeping 变动 → 放行；真改了代码才拦（并列出改了哪些）。
- dogfood 6 场景验证（退场态/从没跑/仅.sdlc变/评审后改码/正常/gate BLOCK）放行与拦截两路径均正确。纯 sh，硬门性质不变。

## [0.16.0] — 2026-06-23

### Added
- **需求树叶生命周期状态同步（C 混合写回 + 三件套强制保证）**：
  - `backlog.py` 加 **STATUS_ORDER / STATUS_SET / STAGE_TO_STATUS** 权威枚举（单一事实源；CSS/SKILL/钩子/reconcile 都引此）。
  - `backlog.py lint` 加 **bad-status** 校验（`status` 取值须 ∈ 枚举；`status: banana` 这类现在会被拒）。
  - `backlog.py set-status` 新 op：机械改叶 status（**allow-any 迁移**，只校验值合法不查迁移；叶不存在/非法值正确拒绝）——写回三件套的共享原语。
  - **post-checkout git 钩子**（`references/templates/hooks/post-checkout`）：切分支时把在飞特性源叶 status flush 落盘（C 混合·硬层，git 强制；无需求树则 no-op，永不阻断 checkout）。onboard Phase D 脚手架装钩子 2→3。
  - **driver §1.1b 源叶状态对账（reconcile）**：driver 每次入口对账 source-leaf 叶 status 与 STATE.stage 映射值，落后则补齐（软层，只前进不回退；兜住 Codex 无钩子/worktree/非 checkout 覆盖）。
- **看板可视化重构（4 痛点，DESIGN.md §8 为契约）**：①状态图例（6 色+含义+点击过滤）+ 按 STATUS_ORDER 分段的进度分布条；②搜索框（即时按 id/title）+ 折叠记忆（localStorage）+ 面包屑；③叶详情 4 组分组（身份/定位/关系/交叉）+ depends_on 可点跳转 + 字段 tooltip；④聊天面板 live 监听状态指示 + 引导文案。**在飞特性源叶叠加 live badge**（惰性派生读 STATE，不写文件；无 STATE 向后兼容）。

### Changed
- **看板渲染抽到 `scripts/board.py`**（从 `backlog.py` 抽出，守 800 行铁律；`board` 子命令惰性 import）。`backlog.py` 739→470 行，`board.py` 489 行。
- plugin / marketplace 版本升至 `0.16.0`。

### Notes
- 写回机制选 **C 混合**（稳态 captured/shipped 落盘 + 过渡态惰性派生 + 边界 flush）而非纯急切回写：blast radius 从 L4（碰 5 个 stage skill）压到 L2（driver + backlog.py + 1 钩子），不动 spec/plan/build/validate 4 个 stage skill。状态机 allow-any-set（不挡跳/退）。distilled-from: `session:sdlc-leaf-lifecycle-board-2026-06-23`。

## [0.15.0] — 2026-06-17 ~ 06-23

> 注：本版本号在两条并行开发线上各发生过一次（Codex adapter 线 06-17 未推 + 协作纪律线 06-23 已推 origin），合并时归并到同一 0.15.0 section；后续避免并行线撞版本号。

### Added
- **Codex runtime adapter**：新增 `skills/sdlc/references/runtime-adapters/codex.md`，把 SDLC 抽象接口映射到 Codex 运行时：用户选择(`text_mode`/结构化输入可选)、multi-agent fan-out、只读并行、`apply_patch` 文件编辑、headless 安全默认、web-review Live mode 单渠道纪律、Codex 内不自调 `codex`、repo-local `.agents/skills/sdlc*` discovery。
- **HANDOFF block 契约**：driver §5、STATE 模板、spec/plan/build/validate/review/ship 交接段统一为「阶段 skill 先输出 `## HANDOFF`，driver 作为 canonical writer 写 `.sdlc/STATE.md`」。独立直调阶段 skill 时也必须先产同一 HANDOFF，再作为单写者应用。
- **新增 `references/collaboration-discipline.md`(源码协作纪律)** —— 补上工具此前唯一缺的「源码协作」通用能力,**由 sdlc driver `§1.1` 跨阶段加载**(贯穿 entry→plan→build→review),`sdlc-build §0.2` 用于提交/波内执行:
  - 分支模型按意图分两类(**收敛型短命→主干** / **分叉型长命是设计**:客户定制·私有部署·LTS·上游 fork,优先配置+扩展点而非 fork);
  - 分支命名 `<type>/<summary>` + Conventional Commits;
  - **worktree 按需(不是默认)** + 开/合命令骨架;
  - **并行协作:前置合约(接口先冻/面切分/独立性/自包含简报)+ 收敛安全网(串行收敛 + 先基到最新+重测才合,防 merge skew 与语义冲突)**。

### Changed
- **build wave fan-out 前置 write-set preflight**：从 `plan.md` 读取同 wave 各 phase/task 的 `files` 集合，若有交集则不 fan-out，降级串行或回 `sdlc-plan` 修 wave；避免 plan invariant 错标时多 agent 并发写同一文件。
- `scripts/validate-skills` 将 `references/runtime-adapters/codex.md` 纳入关键共享文件检查。
- `.gitignore` 忽略 `.playwright-mcp/`(浏览器 MCP 会话产物,非源码)。
- plugin / marketplace 版本升至 `0.15.0`。

### Notes
- 结构性兼容性改动（Codex adapter + handoff interface + 协作纪律卡），按完整 SDLC/evolve 维护者透镜处理；不新增顶层 skill，不改 stage 枚举，不改 role-routing 字典。distilled-from: `session:sdlc-codex-compat-2026-06-17` · `session:collaboration-discipline-2026-06-23`。

## [0.14.0] — 2026-06-16

### Added
- **★`sdlc-backlog` `Generate` op：分析工程 codebase → 自动 gen 出带叶的需求树**（Seed 升级；已有项目→树→#4 看板→选叶起特性闭环）。判断性 agent-playbook（写进 SKILL §2.7，像 onboard 读码）+ 确定性脚本落盘。
  - **轴决策**：主轴 `domain_path` = **功能/用户故事**（PM↔业务对齐场景驱动；domain=功能域/epic，叶=用户故事「作为<角色>要<能力>以便<价值>」，禁工程术语）；叶粒度自适应（对齐状态跃迁→depends_on 无环）+ 每域上限防碎。
  - **4 可选交叉视图字段**（叶 schema 扩展，非必填，REQUIRED_FIELDS 不变，存量树仍 lint clean）：`actor`/`failure_class`(枚举 funds·consistency·compliance·experience)/`contract_refs`(list)/`data_owner`；lint 校验取值合法性。
  - **`write-tree` 脚本 op**：merged tree JSON → 叶 `.md` 文件（机械落盘，已存在跳过不覆盖人工改）。
  - **多 agent 两阶段编排**（§5.6）：orchestrator 归纳功能域 → fan-out 一域一 agent 各写草稿（隔离）→ 合并(去重/cross_link/depends_on 无环/每域上限)→ 人审预览(复用 #4 看板)→ write-tree+lint。复用 Task-or-sequential + 单写者，不引新基建。
  - **#4 看板叶详情显示 4 交叉字段**（有值即见；高级筛选/着色 Deferred）。
- 输入复用 `sdlc-onboard` 的 surface-map（无 PROFILE 先 onboard）+ 深读 contracts/模块/schema/docs。

### Notes
- 全 **additive**：未加顶层 skill（Generate 是 backlog op）、未动 stage 枚举/routing/STATE 模板；叶 schema 扩展为**可选**字段（REQUIRED 不变）。守三铁律。
- 本期 build 产脚本+playbook；**dogfood 真跑生成器于 workspace/20260615-vendor-research** 在 validate 阶段验。Deferred：轴自动判定 / 看板高级交互(筛选着色) / 不依赖 onboard 的独立深分析。
- distilled-from: `session:sdlc-tree-generator-2026-06-16`（5 框架发散~30 轴候选 + a1/a2/a3 网页审）。

## [0.13.0] — 2026-06-16

### Added
- **★Retire 标源叶 shipped 时，把 evolution entry 也写进该源叶 `## sdlc 记录` 段**：当退场特性源自需求树（有 `--leaf`）且有 `--evolution-entry` 时，同一条蒸馏教训除 append `.sdlc/EVOLUTION.md`（全局流水，不变）外，**也 append 进该源叶 `.md` 的 `## sdlc 记录` 段**（段缺则建）——使 `.sdlc/requirements/` 需求树成为**带 sdlc 记录的活档案**，每片叶随身携带它 ship 时的耐久结论。新增 `_append_leaf_sdlc_log(leaf_path, entry)`；`cmd_retire` JSON 输出加 `leaf_evolution` 字段。`scripts/test_backlog.py` `RetireTest` +4 用例（挂叶正路径 / 无 entry 不挂 / 段已存在追加不重复建头 / 无叶仅 EVOLUTION）。

### Changed
- `_mark_leaf_shipped(req_root, leaf_id)` **返回命中叶的绝对路径或 None**（替代原 bool）——供 cmd_retire 拿路径做叶挂载；`leaf_shipped = path is not None` 语义不变。内部重构，无外部调用方。

### Notes
- 全 **additive**：未加顶层 skill、未动 stage 枚举/routing/STATE 模板/契约。**降级**：无 `--leaf` / 叶未命中 / 无 entry → 不挂（= 旧行为）；sdlc-pilot 自身无需求树 → 永不触发。**幂等**沿用 retire 的 archive-exists 守卫。EVOLUTION.md 行为完全不变。
- 文档：`sdlc-backlog/SKILL.md §6` Retire 四步表 ③ + 回流目标段 + 顶部 op 描述已同步。driver §2/§4 的 Retire **高层**描述不赘述此 op 子细节（细节归 backlog SKILL，避免 driver 膨胀；其既存 PROFILE/EVOLUTION 措辞本特性不动）。
- dogfood：用 sdlc-pilot 自己 `/sdlc` 流程开发（worktree-free，feat/evolution-leaf-attach，spec+plan 走网页审）。distilled-from: `session:sdlc-evolution-leaf-attach-2026-06-16`。

## [0.12.0] — 2026-06-16

### Added
- **★`sdlc-backlog` 需求树看板（双表征 + 实时对话编辑）**：给 `scripts/backlog.py` 加三命令——
  - **`tree`**：把整棵需求树导成 `domain→subdomain→leaf` 嵌套 JSON + `summary`（total/by_status/ready_count），给 agent 一次拿全貌（与 readyqueue/coverage 的切片互补）。内部 `build_tree(leaves)` 与 board 共用（DRY）。
  - **`board`**：渲染**自包含 HTML 看板**（纯标准库拼装、内联 CSS+JS、无模板引擎/网络字体、离线可开）——**左侧**三级折叠树（原生 `<details>`，叶卡含 status 徽章/priority/risk/依赖 + 每 domain coverage 进度条，点叶=选中）；**右侧常驻聊天面板（chatbot）**：点叶选中后，面板顶部显示该叶**完整详情**（标题/状态/优先级/风险徽章 + 域/old_system_ref/依赖 + 需求描述/验收线索/老系统参照正文，数据经 `leaf-data` JSON 嵌入），下方按 `你/agent` 气泡对话，底部输入框，per-leaf 会话。复用 web-review **Live mode** + `server.py`（不改后端、不依赖 annotate.*）把页面当 agent 的眼睛和手——发送 `POST /feedback`→agent `curl /wait` 收到→答疑/`Edit` 改叶/`move` 迁域→写 `replies.json`+bump `/rev`→页面追加 agent 气泡 / 树变即 reload；线程靠 `feedback-history.jsonl`+`replies.json` 重建（刷新不丢）= **给 backlog 补一道人看 + 对话可编辑的 review gate**。渲染只读（改树由 agent 单写者经 Edit/move）。
  - **`move`**：叶迁域（mv 文件 + 改 `id`/`domain_path` + **改写全树 `depends_on` 引用**），幂等拒覆盖。`backlog.py` 第 2 个**写树** op（retire 之后）。
- **★仓根 `DESIGN.md`（首次建立设计契约）**：sdlc-pilot 网页类产物的视觉/交互宪法——风格方向（暖色编辑感 + 硬投影）、色板 token（奶油/鼠尾草绿 + status/priority 语义色）、字体/8px 间距、组件、交互态（hover/focus-visible/选中叶）、a11y（对比 AA / 原生 details 键盘 / reduced-motion）、响应式。`design` 角色卡评审以它为基准。
- **`examples/requirements-fixture/`**：3 domain / 6 叶的示例需求树（含依赖链 + 多 status），供 board e2e 与演示；`lint` clean。

### Changed
- `sdlc-backlog/SKILL.md`：顶部 op 枚举加 Tree/Board/Move；新增 §4.4 Tree、§4.5 Board、§5 Move 章节；Retire 顺延为 §6（出口→§7、边界→§8）。

### Notes
- 全 **additive**：未加顶层 skill（tree/board/move 是 backlog 的 op）、未动 stage 枚举、未动 role-routing。守三铁律（可移植纯标准库 / 纯文件单写者 / 不加顶层 skill）。
- chatbot = agent 经 web-review Live mode 驱动（**不引独立 AI 后端**），右侧聊天面板自建（不复用 annotate 批注层 UI）。**Deferred**：工程→需求树自动生成器（backlog Seed 升级）、独立 AI 看板应用。
- dogfood：本特性用 sdlc-pilot 自己的 `/sdlc` 流程开发（独立 worktree `feat/backlog-review-board`）。distilled-from: `session:sdlc-backlog-board-2026-06-16`。

## [0.11.1] — 2026-06-16

### Changed
- **spec/plan 复核 gate 把「网页审(web-review)」从可选修辞收紧为硬性一次性告知**:此前 `sdlc-spec` §2.9 的「主动提醒」自带"简单 spec 可省那行"逃生舱口、`sdlc-plan` **根本没有**用户确认 gate 提示块(web-review 只埋在末尾可选附录),导致执行模型偏简洁时总是省略、用户从不被问到要不要划词批注。
  - `sdlc-spec` §2.9:`主动提醒` 改为「硬性告知 · 一次性」——括号「网页审」那行**必须出现在复核提示里**,不得以"默认更快/spec 简单"为由省略;选不选仍归用户。
  - `sdlc-plan`:**新增 §6.4 用户确认 gate**(呈现定稿 plan 的提示模板,含必含的「网页审」一行 + "只有用户确认后才前进"纪律),与 spec §2.9 对齐;原 §6.3 尾部可选附录降级为纯「机制说明」,把硬性告知职责让给 §6.4。
- **driver §0.3 新鲜度自检从"best-effort 顺手探"收紧为"入口必做"**:此前措辞("每次入口顺手探一下"+ 标题 best-effort)被执行模型当可选,导致 `/sdlc` 入口几乎从不真去探工具源是否落后 upstream。改为**执行硬性**(每趟 driver 入口必跑,不得以"上次探过/多半最新"跳过)同时**保留输出静默·非阻塞**纪律(只有落后才一行,失败/最新静默);并补一句点明 driver 是唯一新鲜度闸口(子技能直调不带自检,靠 driver 兜底)。
- 三处均为纯措辞精修(additive/收紧),不改 gate 判定权、不改"批准前不前进"与"自检非阻塞"纪律,不动 stage 枚举/routing/STATE/契约。distilled-from: `session:sdlc-evolve-webreview-prompt-2026-06-16`。

## [0.11.0] — 2026-06-16

### Added
- **`.sdlc/` git-track 策略（跨机器/团队持久）**：`.gitignore` 改为 `.sdlc/*` + `!archive/` + `!EVOLUTION.md` + `!PROFILE.md`——**在飞工作态**（顶层 spec/plan/STATE/validate/review）仍本地忽略（churn 不入历史），**已完成/已蒸馏产物**（退场归档 + 演进史 + 项目记忆）纳入 git。退场（Retire op）是把工作态转入 `archive/` 的那道闸。附**隐私提醒**（CLAUDE.md + README）：track 前确认 archive/EVOLUTION 无密钥。

### Changed
- **★Evolution log 独立化（PROFILE 结构重构）**：把 0.10.0 做成 PROFILE 一节的 `## Evolution log` 提为**独立 `EVOLUTION.md`（唯一正屋）**，PROFILE 仅留一行指针。理由：PROFILE 六节是**有界快照**（每会话整篇读），Evolution log 是**无界 append 流水**，本性不同 → 分文件，避免流水撑爆 PROFILE。
- **retire 回流单路径**：`backlog.py` 的 `_append_evolution` 简化为 `(sdlc_dir, entry)` 永远写 `EVOLUTION.md`；**移除 `--profile` 参数**（0.10.0 刚引入、无外部依赖，安全简化）。`test_backflow_to_profile_section`→`test_backflow_always_evolution_md` + 新增 `test_retire_rejects_profile_flag`（12/12 绿）。

### Notes
- 全 **additive**：未动 stage 枚举、未加顶层 skill、未动 role-routing。dogfood：现有 `.sdlc/archive/{sdlc-backlog,feature-retirement}` + `EVOLUTION.md` 首次入仓。distilled-from: `session:sdlc-feature-retirement-2026-06-16`。

## [0.10.0] — 2026-06-16

### Added
- **★`sdlc-backlog` 新增 `Retire`（特性退场 / close-out）操作**：当一个特性走到 `stage=done`，统一收尾其 `.sdlc/` 工件生命周期——① 归档 `spec/plan/validate/review/STATE` → `.sdlc/archive/<date>-<feature>/`；② 把 `STATE.Decisions log` 里**耐久**的决策/教训/新风险蒸馏回流 `PROFILE.md ## Evolution log`（无 PROFILE 兜底 `.sdlc/EVOLUTION.md`）；③（若源自需求树）标源叶 `status=shipped` → ready-queue 自动解锁下游叶；④ 清空 STATE 交还下个特性。backlog 因此成为特性生命周期的**两端书挡**（选叶起特性 / 退场收尾）。
- **`scripts/backlog.py retire` 子命令**（纯标准库）：承载退场的确定性机械部分（归档移动 / 标 shipped / 回流追加 / 幂等守卫）；`scripts/test_backlog.py` 新增 `RetireTest` 6 用例（归档清栈/标叶解锁下游/回流 PROFILE/回流兜底/幂等拒覆盖/无叶降级）。**retire 是 backlog.py 首个写树操作**（派生 op 仍只读）。
- **填补 backlog 已知缺口**：叶状态机的终态 `shipped` 回写此前被委托给"尚不存在的子系统 B"（ready-queue 因此永远解锁不了下游）；Retire 填上这个回写点。中间态逐阶段回写与调度循环仍属未来 B。
- **回流载体**：`PROFILE.md` 新增 `## Evolution log` 段（append-only，区别于 onboard 的静态 `Known risks`），使完成特性的耐久决策作为长寿 context 持续指导后续演进。

### Changed
- **driver**：§2 新增"退场前置"——入口检测到 `STATE.stage==done` 时**先于**三主分叉路由到 backlog Retire；§4 路由表加 `done` 行；§5 交接说明 done 退场由 backlog 执行（driver 只路由不亲自归档）。
- **STATE 模板**：把悬空的"归档或清空"改为明确退场指引；新增 `source-leaf` 字段（记特性源叶，供 Retire 回写 shipped）。

### Notes
- 全 **additive**：未动 stage 枚举（`done` 已在内）、未加顶层 skill（Retire 是 backlog 的 op）、未动 role-routing 取值字典（skill-maintainer 已覆盖）。
- 范围切线 **L0**（仅终态退场闭环）；逐阶段叶回写 / archive 入 git / 子系统 B / backlog review 看板均显式 Deferred，各自独立特性按 SDLC 逐个做。distilled-from: `session:sdlc-feature-retirement-2026-06-16`。
## [0.9.1] — 2026-06-15

### Added
- **container.md §1 + deployment-patterns §8 preflight：registry 与集群同地域告警**：跨地域 registry 会让用户卡在无端 `ImagePullBackOff`（只见 hang、不知为何），推镜像前先比对地域，不同则**先告知用户并选**（同域仓库 / 公网 endpoint / 跨域复制）；同域优先走 VPC 内网 endpoint（私网、免费、快）。
- **container.md §2.5 + deployment-patterns §8：部署必产出可直达地址**："部署成功"重定义为"用户能直接访问"而非"Pod Running"。收尾自动建 `LoadBalancer` Service（**默认内网/intranet IP**，除非明确要公网），轮询拿到 `EXTERNAL-IP` 后把 `<IP>:<port>` + 一条 `curl` verify 交给用户，**绝不停在 ClusterIP**；内网 LB 注解 provider-specific（ACK/EKS/GKE 示例在卡内）。

> 继续把 **deploy-aliyun 实战坑**沉淀进 sdlc-ship 通用层（ACR 跨地域卡住 + 部署完无法访问）。distilled-from: `deploy-aliyun(skill)` · `session:secret-no-transmit-ingest-2026-06-15`。

## [0.9.0] — 2026-06-15

### Added
- **★新增 `sdlc-backlog` 流程 skill（pre-spec 项目级 stage，子系统 A）**：把"散点式涌现的需求 / 待重写老系统的功能点"测绘成一棵**递归需求树**（`<target-repo>/.sdlc/requirements/` 的 `domain→subdomain→leaf`，复用 kb-manage 结构）。五操作：**Seed**(老系统→骨架) / **Ingest**(散点需求归类成叶) / **Coverage**(按 domain 迁移 burndown) / **Ready-queue**(派生解依赖的就绪叶 → A/B 契约) / **Lint**(断依赖/重复 old_system_ref/缺字段/孤儿)。叶 schema 10 字段含双视图(`old_system_ref`/`new_domain_path`,解 rewrite≠1:1)、`cross_link`(跨域多父)、`risk_level`(供调度器分诊)。
- **`scripts/backlog.py`**（纯标准库，无第三方依赖）：承载 readyqueue/coverage/lint 的机械派生，附 `scripts/test_backlog.py`（stdlib unittest，5 用例全过）。
- **家族契约同步**（加流程阶段的完整 4 处 + 计数）：STATE 模板 stage 枚举加 `backlog`（项目级，与 onboard 同类，解耦于单特性 STATE）；driver §2 新增正交 backlog 分叉（不改原三主分叉）+ §4 路由表加行 + §5 内嵌 schema 枚举同步；role-routing §5 R10 breadcrumb（编辑 backlog skill 由 R10 覆盖，需求树**数据**是运行时产物不进路由）；onboard Phase A 顺带探测已有 backlog；plugin/marketplace/CLAUDE/README/skill-maintainer 的"流程 skill 计数" 7→8。
- **README 技能枚举补全**：§概念表 / 文件树 / 「流程 skill」蒸馏来源表 / 使用场景表 均补上 `sdlc-backlog`，并**回填**此前遗漏的 `sdlc-ship` 行（README 自 ship 加入后未同步）。

### Notes
- backlog 是继 ship 之后第二个"真·生命周期阶段"例外（新增顶层 skill），守 CLAUDE.md 铁律 #1 的 carve-out；机制进 sdlc-pilot、需求树**数据**留目标项目（类比 kb-manage）。
- 子系统 B（`sdlc-loop` 调度器：dequeue ready-queue→pipeline→回写→停 + 定时/事件触发 + 成本分诊门）为本次**非目标**，将单独走完整 `/sdlc`。distilled-from: `session:loop-engineering-article(Addy Osmani)` · `kb-manage` · `tb-loop-driver`。

## [0.8.1] — 2026-06-15

### Added
- **deployment-patterns §7 密钥纪律加厚**：§7.1 **绝不存储且绝不传输**（不回显/不进日志/不拼 URL/不外发/不截图，真值除注入运行时外不在任何留痕处出现）；§7.2 **摄入侧坐标与密钥分离**（从台账/控制台/文档读配置只取坐标，密钥就地跳过不外带；"缺授权 ≠ 拒绝用户"——换有授权通道拿坐标）；§7.3 **创建/校验 secret 安全手法**（`--from-file` 本人输入 + 用完 shred；校验只看 key 名/条数，禁 `-o yaml`/`-o jsonpath`；kubeconfig 私钥不 cat）；§7.4 **泄露即轮换**。
- **deployment-patterns §7.5 可切换多环境坐标清单**：一份坐标清单（context/namespace/host/registry/域名），坐标与密钥分离（清单只存 Secret 名），切环境 = 改一个字段、命令骨架不变、可审计。
- **deployment-patterns §8 新增 preflight 就绪门**：环境晋级前先过"工具齐 + 登录态齐 + 目标 env 坐标无缺"，缺则停、不带半套上线。
- **deploy-targets/container.md 命名空间幂等前置**：apply 前 `get || create` 确保 namespace 存在，**绝不自动删 namespace**（级联删资源）。

> 以上为 **deploy-aliyun skill 的可移植子集**蒸馏进 sdlc-ship 通用层（厂商专属 `aliyun`/ACR 命令与扫码读文档、新手手把手交付按 R10 可移植/契约边界不蒸）。distilled-from: `deploy-aliyun(skill)` · `session:secret-no-transmit-ingest-2026-06-15`。

## [0.8.0] — 2026-06-12

### Added
- **driver §2.1 PROFILE 缺失提醒**:greenfield 一路 spec→build 不产生 PROFILE,项目会长出大量代码却无工程持久记忆。driver 每次入口探"有源码但无 `.sdlc/PROFILE.md`" → text_mode **软提醒**补 onboard(不阻断);建议 greenfield 首个 feature build 后补。补 #3。
- **sdlc-onboard AI-readiness 低分软推荐**:体检健康分 **< 阈值(默认 7/10)** → 写完 PROFILE 后软推荐起一个 remediation feature 补缺口(CLAUDE.md 级联 / scoped 命令 / 类型·测试 baseline / AGENTS.md 软链),整改走 L1+Skip-TDD。**只推荐不强制**,onboard 不因低分阻断。补 #4("保证 AI 友好"的软入口)。
- 两条均为 SKILL.md 行为追加,守三铁律(不新增顶层 skill、不动 stage 枚举、可移植 text_mode)。distilled-from: `session:traffic-domain-2026-06-12`。

## [0.7.1] — 2026-06-12

### Added
- **ai-readiness 卡:CLAUDE.md 级联判断 + AGENTS.md 软链约定**(append-only)。维度 1 补「用 PROFILE.surface-map 当输入决定该在哪几层建 CLAUDE.md——每个有『局部+代码看不出+代价高』规则的面 = 一层 `src/<surface>/CLAUDE.md` 候选,面小且规则全局则单根足够」;「好的样子」补 `AGENTS.md` 软链到 `CLAUDE.md`(`ln -s`,git mode 120000)= Codex/Claude 单一事实源免漂移,胜过指针文件。distilled-from: `session:traffic-domain-onboard-2026-06-12`。
- 仍待办(结构性,需对 sdlc-pilot 跑完整 /sdlc):driver greenfield 无 PROFILE 时强推 onboard;AI-friendly 保证门(体检阈值 gate)。

## [0.7.0] — 2026-06-11

### Added
- **driver 新鲜度自检（§0.3，best-effort 非阻塞）**：`/sdlc` 每次入口顺手探测 sdlc-pilot **工具源**是否落后 upstream（探源同 evolve §5 → `git fetch` + `rev-list --count HEAD..@{u}`）；落后则 text_mode **一行提示**「源落后 N 提交，`git -C <源> pull` 可更新（本次仍用当前版本）」，**绝不**自动 pull、绝不打断本次流程；探测失败（离线 / 无 upstream / 只读缓存 / 非软链安装）一律静默跳过。与 §1.1 边界守卫正交：守卫管「特性串台」，本节管「工具版本新鲜度」。

### Changed
- **spec/plan 复核 gate 主动提醒网页审**：web-review 此前只埋在 gate 描述之后的「可选」段，用户复核那一刻看不到这条路、得自己知道。现 `sdlc-spec`§2.9 复核提示框内嵌一行「spec 长/多节多表逐条批太累？说『网页审』，我渲染成可划词批注的本地网页」并加「主动提醒」指令；`sdlc-plan`§6.3 呈现定稿 plan 请确认时同样主动提一句。简单文档可省、默认聊天批更快。

### Fixed
- **web-review playbook 过时文案**：`playbook.md`§3「告诉用户怎么标」结尾的「提交后回对话说一声」是 auto-collect + 逐条回复 UI 闭环（0.5.0/0.6.0）之前的旧指引；改为「提交即自动回收（Live mode 下 agent 前台 `/wait` 当场拿到，文件式下读 `feedback.json`），改完会在每条批注下回复，用户不必回对话手动转述或贴回」。

distilled-from: `session:sdlc-evolve-web-review-freshness-2026-06-11`。

## [0.6.0] — 2026-06-11

### Added
- **web-review 逐条回复(agent → 用户 UI 闭环)**：agent 处理完批注后写 `replies.json`（`{批注id: 回复文本}`）到审阅 outdir，`annotate.js` 每 3s 轮询 `/replies.json`，在每条批注下渲染「↩ agent」回复块——用户在浏览器即可看到每条意见被怎么处理，形成「批注 → 修改 → 回复」的可视闭环。`playbook.md` §3.6 写入机制（与重跑 build 同一轮做）；`.gitignore` 忽略运行时 `replies.json`。

### Changed
- **web-review 提交成功文案**：从「已提交！回到对话里说一声，我来读取并统一修改。」（Live mode 下已过时）改为「已提交！agent 正在读取并统一修改，改完会在每条批注下回复。」，与 Live mode 自动回流 + 逐条回复一致。

distilled-from: `session:web-review-dogfood-2026-06-11`。

## [0.5.1] — 2026-06-11

### Fixed
- **web-review 自动刷新失效**：0.5.0 的 Live mode 注入了轮询 `/rev` 的 poller，但 `build.py` 从不写 `rev` 文件 → `/rev` 恒 404 → poller 永不触发 reload，用户只能手动刷新。修复：`build.py` 每次 build 写一个单调递增的 `rev` 文件，rebuild 后页面真正自动刷新。

### Added
- **web-review 批注历史保留**：批注此前只在 JS 内存里，一旦 reload（恰好自动刷新会触发）即全部丢失。现 `annotate.js` 把批注持久化到 `localStorage`（按页面路径+标题分键），reload/自动刷新后自动恢复列表并尽力重标高亮（跨节点长引用找不到则保留列表项）；`server.py` 每次 `/feedback` 追加一行到 `feedback-history.jsonl`，多轮提交可回溯（`feedback.json` 仍存最新一次）。
- **web-review 可见折叠按钮**：批注面板折叠此前只藏在「双击标题」里、不可发现。`annotate.js`/`annotate.css` 在面板标题加一个可见折叠按钮（‹），点击收起到侧边把手，双击标题仍可收起。

distilled-from: `session:web-review-dogfood-2026-06-11`（腾讯 MMP spec 划词复核实测）。

## [0.5.0] — 2026-06-11

### Added
- **web-review Live Mode（实时双向复核，可选升级）**：把"用户提交后回对话手动 signal"升级为 agent 前台阻塞 `curl /wait` 的 HTTP 长轮询——提交瞬间自动回流批注，改完页面自动刷新，形成 `present→await→revise` 的 human-on-the-loop gate 循环。机制只用"前台阻塞 shell"通用原语，**跨引擎（CC/Codex）都实时，不依赖任何 harness 特性**。落地：`server.py` 换 `ThreadingHTTPServer` + 加 `/wait` 长轮询端点（`threading.Event`/slot，`/feedback` 语义不变 + 仍写 `feedback.json` 兜底）；`build.py` 模板注入 `/rev` 自动刷新 poller；`playbook.md` 新增 §6 Live mode（写原则）；`test_live.py` 长轮询回归测试（释放/不死锁/超时204/submit-before-wait）；`sdlc-spec`§2.9 与 `sdlc-plan`§6.3 各加一句指向 §6。**硬约束**：必须 `ThreadingHTTPServer`，否则挂起的 `/wait` 堵死 `POST` → 死锁。distilled-from: `session:web-review-live-2026-06-11`。

## [0.4.0] — 2026-06-10

### Added
- **web-review 可选复核 gate 机制**(`skills/sdlc/references/web-review/`):把 spec/plan 渲染成「划词加批注」的本地网页让用户标注,零依赖 localhost 服务器回收 `feedback.json`,agent 再统一改回源文档。含 `playbook.md`(原则) + `build.py`(md→可批注页) + `annotate.js`/`annotate.css`(通用批注层) + `server.py`(回收服务器)。`sdlc-spec` §2.9 与 `sdlc-plan` §6.3 的用户复核 gate 各挂一句**可选**引用——文档长/逐条批太累时用,默认仍走 text_mode 聊天批,不改"批准前不前进"纪律。distilled-from: `session:spec-web-review-2026-06-10`。

## [0.3.2] — 2026-06-06

### Changed
- **skill-maintainer 卡补一条安装教训**(经 `/sdlc evolve` dogfood 蒸入):软链装完要验 `readlink ~/.{claude,codex}/skills/sdlc` 落点是可写 git 仓 + 有 plugin.json,否则 evolve 探源静默失败;技能在新会话才注册,当前会话 dogfood 需把 playbook 当数据手动跑。distilled-from: `session:evolve-dogfood-2026-06-06`。
- 首次实跑验证 `/sdlc evolve` 全闭环(探源→临时分支→lint→additive 守卫→人工检查点→owner 直推 main)。

## [0.3.1] — 2026-06-06

### Fixed
- **evolve 探源支持 Codex**:`evolve-loop.md` §5 探源同时认 `~/.claude/skills/sdlc` 与 `~/.codex/skills/sdlc`(原只查前者,纯 Codex 用户探不到可写源)。
- **README**:安装节补 Codex 全局技能目录 `~/.codex/skills/` 的软链装法(等价 `~/.claude/skills/`),两引擎共用一份可写源。

## [0.3.0] — 2026-06-06

时用时新自更新能力 `/sdlc evolve`(两轴表达,不新增顶层 skill)。

### Added
- **`skill-maintainer` 角色卡**(`roles/skill-maintainer.md`):唯一作用于工具自身的维护者视角——防臃肿 / additive 合并 / 防孤儿 / 溯源 / 可移植 / semver / **自我修改安全**。由 role-routing **R10**(改 `skills/**`·`*SKILL.md`·`references/**`·`.claude-plugin/**`)加载。角色 7→8。
- **`evolve-loop.md` playbook**(`references/`,与 distillation-loop 并列的数据):6 步管道(捕获→探源→落位→发布闸→回流→回报)+ **自我修改四层安全闭环**(临时分支 + lint + additive-only 守卫 + 人工检查点 + 原子可逆)+ GitHub 回流(owner 直推 main / 第三方 fork+PR;无 gh 降级手动 PR)。复用 distillation-loop 做落位,不重写方法论。
- **driver `/sdlc evolve` 子命令**(meta,非 stage、不进 STATE 枚举):加载 evolve-loop + skill-maintainer 透镜;触发语"蒸馏进 sdlc / 沉淀到 sdlc / evolve the skills / 自更新"。
- **小改/大改机器可判 guard**:evolve 物理上只做 append-to-existing;碰契约/新建文件即 escalate 走完整 `/sdlc`。

### 蒸馏新增源
kb-manage · sop-extractor · skill-creator(writing guide)· session:sdlc-evolve-design。

### 说明
- 设计依据 `docs/specs/2026-06-06-sdlc-evolve-design.md`。
- 铁律 #1 **不动**:meta 能力用"角色卡 + playbook + 驱动入口"表达,family 仍 driver + 7 流程 skill。CLAUDE.md "怎么迭代" 表加 meta 行。

## [0.2.2] — 2026-06-06

打包自包含修复:强门禁脚本归位到技能目录,三种安装方式路径一致。

### Changed
- **`sdlc-guard` 迁入 `skills/sdlc/scripts/`**(原在仓库根 `scripts/`)。运行时依赖随 sdlc 技能自包含 → 插件 / 软链 / Codex 三种装法路径都一致;之前软链装法直连路径会落空、只靠 onboard 拷贝兜底。`validate-skills`(开发期 lint)留在仓库根。
- 同步更新引用:driver §1.1、onboard Phase D、pre-commit hook(plugin-cache 查找路径)、README、设计 spec。
- **lint 加 §7**:校验 `sdlc-guard` 存在/可执行 + hook 查找路径未漂移,防此类位置不一致再次发生。

## [0.2.1] — 2026-06-05

流程 skill 去"命令手册化":skill 是**约束 + 原则**,不是 bash cookbook。

### Changed
- **onboard Phase A 重写**:~70 行脆弱 bash(`find`/`grep`/`awk` 一行流,带 zsh-glob/wc-total/嵌套清单/噪声等坑)→ ~20 行「采什么(4 视角表)+ 避坑原则」。之前 dogfood 找出的"缺陷"多是规定命令自身的 bug,原则化后消失。
- **去 cookbook**:onboard/driver 空仓判定、plan spec-获批检查、review base 分支探测链、各入口 `ls -la`/`ls` 检查 → 全改为原则/要确认的事。
- **保留**:`git diff --name-only` 三连(稳定且是路由契约输入)、`scripts/sdlc-guard` 调用(确定性强门禁)、`references/languages/*`·`deploy-targets/*`(参考卡,具体命令即交付物)。
- **CLAUDE.md 加铁律 #4**:skill 约束"做什么/为什么/避哪些坑",不规定"怎么执行命令";附"流程 vs 环境工具调用"判据,防蒸馏退回命令手册。

### Fixed
- **README 安装章节**:方式二软链循环漏了 `sdlc-ship`(枚举技能名易漏)→ 改为遍历 `skills/*/`,永不漏新增技能;路径去硬编码,适配"全新克隆"场景 + 加自检。

## [0.2.0] — 2026-06-05

build 后的能力扩张(角色 7、流程 skill 7、+ 语言包 / 部署)。

### Added
- **architect 角色**(全链路数据结构/契约对齐,routing R8 跨 ≥2 面触发)。
- **ai-readiness 角色**(面向 AI 友好度/可维护性,蒸 arch-doctor 10 维+23 模式;onboard 只读体检 → PROFILE;routing R9)。整改走 feature loop,不另起 skill。
- **doubt-driven 对抗性自我证伪**(spec §2.5,架构/数据/契约决策前)+ **ADR 模板正式化**(spec §2.7)。
- **设计契约前置**(spec §2.6b → DESIGN.md)。
- **7 语言包**(`references/languages/`:Python/TS/Go/Rust/Kotlin/Swift/Java-Spring,陷阱+测试+lint+LSP+框架,命令实测;routing §7;角色卡/validate/ai-readiness 接入)。
- **work-type 流程画像**(STATE:feature/remediation/hotfix,偏置 granularity 不取消硬门)+ `/sdlc next`。
- **并发/边界硬门**(`scripts/sdlc-guard` + `pre-commit` hook,git 执行模型绕不过;STATE branch/worktree 戳;多特性并行引导 worktree)。
- **retro→distillation**(从走过完整 loop 的 session 提炼,门控)。
- **★sdlc-ship 部署阶段**(第 7 流程 skill,`review→verify→ship`):环境晋级流水线 dev→staging→canary→full,每段 deploy→smoke→门→晋级/回滚;**适配多目标**(`references/deploy-targets/{static-site,container,vps}.md`)+ 通用方法论(`deployment-patterns.md`);项目特定配置从目标工程 PROFILE.Deploy/CLAUDE.md 抽,不预置;密钥不入仓。onboard 加只读部署探测。

### 蒸馏新增源
arch-aifriendly-doctor · adhd · doubt-driven-development · plan-ceo-review · session-miner/retro/orchestrator-flow-reflect · ECC 全语言包(python/go/rust/kotlin/swift/java-spring testing+security)· rust-*/swift-* 用户技能 · deployment-patterns/land-and-deploy/setup-deploy/gsd-ship/publish-research-site。

## [0.1.0] — 2026-06-05

首个可安装版本(Claude Code 插件)。

### Added — 核心
- **主线**:`sdlc` driver + 6 流程 skill(onboard / spec / plan / build / validate / review)。
- **角色卡(6)**:qa · client-dev · server-dev · design · big-data(stub)· architect(全链路接缝)。
- **validate 模式(3)**:correctness · e2e(Web/OpenAPI/App)· eval-bench。
- **路由**:`role-routing.md` R1–R8(改动代码 → 角色 + 验证模式;含 R7 配置型工程、R8 跨链路)。
- **状态契约**:`PROFILE.md`(项目级)+ `STATE.md`(feature 级)+ `sdlc-gate` 行。

### Added — 工程/纪律
- **改动驱动路由** + **跨会话状态持久化**;**Task-or-sequential 降级**(Codex 可跑)。
- **build wave 并行执行**(同 wave 多阶段 fan-out)。
- **eval 标准前置**(spec §5)+ **设计契约前置**(spec §2.6b → `DESIGN.md`)。
- **可选发散 ideation**(`divergence-frames.md`,蒸馏 adhd)+ **范围塑造**(spec §2.4b)。
- **受评接收纪律**(`receiving-feedback.md`,防过度修复)。
- **push 前 SDLC 检查**:本地 `pre-push` hook(纯 shell,读 `sdlc-gate`)。
- **并发/边界硬门禁**:`scripts/sdlc-guard`(确定性检测 STATE 与 branch/worktree 串台)+ `pre-commit` hook(git 执行、模型绕不过);STATE 加 `branch`/`worktree` 戳;driver 入口软层 + onboard 询问安装;引导用 worktree 做多特性隔离。
- 打包为插件(`.claude-plugin/`)+ `CLAUDE.md`/`AGENTS.md` 维护契约 + `scripts/validate-skills` 结构 lint。

### 蒸馏自
superpowers · gstack(+ review/specialists)· GSD(+ ai-evals.md)· agency-agents(MIT)· adhd(MIT)· 用户自有 skill(hp-* / explorer-* / startup-* / tb-* / web-api-reverse-engineering)· Playwright MCP。详见 `README.md` 溯源表 + `docs/distillation-source-map.md`。

### 已知 / 待办
- 仅 dogfood 过 onboard(测 agentic-config-demo);完整 feature 主线端到端试跑待做。
- App E2E 工具(Maestro)选型待实测;big-data 角色为 stub。
- 见设计 spec §13。
