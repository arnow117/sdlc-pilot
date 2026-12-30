# 可运行的项目自检示例

将本目录复制到一个 Git 仓库中。在复制出的目录运行，使用 Git 和 Python 3.9 或更新版本。示例只检查本地结账模块，无需插件、额外依赖、服务或账号。接入项目时，把目录放在能从其中导入原有 `unittest` 模块的位置，或按项目现有测试工具改写执行部分。让仓库 README 或贡献指南链接到实际命令。需要项目技能时，让它导航到同一指南并指明工作目录。

```bash
python3 -B self_check.py doctor
python3 -B self_check.py audit
python3 -B self_check.py run
python3 -B self_check.py run --case CHECKOUT-FREE
```

每个自动用例都在独立进程中运行，使用临时的空 Python 字节码缓存目录。即使源码的文件大小和修改时间未变，也会重新读取业务源码，保留项目已有缓存。

普通 `run` 执行当前必验用例，`--case` 可指定活动的必验或可选场景。运行前确认测试及其依赖可信，按项目指南准备隔离数据。所有运行同时报告当前必验范围的覆盖。审计只读取声明和文件，使用 Git 查询 HEAD，不运行用例。JSON 里的 HEAD 标识所在提交，检查读取的是工作树内容。若需绑定交付版本，在干净候选副本中复跑并记录工作区和环境。用例行中的 `command` 是可复跑的参数列表，使用当前解释器和公开的 `run --case` 入口。

| 结果 | 判读 |
|---|---|
| `doctor` 返回 0 / `ready` | 找到 Git HEAD，两个声明可读取。覆盖与执行仍未检查。 |
| `audit` 返回 0 / `coverage_only` | 当前必验声明未发现映射缺口。执行结果为 `NOT_RUN`，需要运行才能取得通过证据。 |
| `run` 返回 0 / `pass` | 当前必验覆盖完整，且所有必验场景本轮通过。 |
| `run` 返回 0 / `partial` | 指定场景通过，仍有必验场景本轮未跑，或本范围没有必验项。 |
| 返回 2 / `attention` | 看到当前必验覆盖缺口、所选场景缺实际通过、人工项待验，或环境探查缺依据。查看逐项状态。 |
| 返回 1 / `fail` | 选定测试命令实际失败、输入不可读或请求的场景未归入活动范围。 |

例如，当前样例的 `CHECKOUT-FREE` 在 `audit` 中映射到自动化命令且 `NOT_RUN`。执行 `run` 后该项才报告 `PASS`。`CHECKOUT-WORDING` 是可选的人工步骤，`run --case CHECKOUT-WORDING` 返回 2，等待真人观察。`CHECKOUT-LEGACY`、`CHECKOUT-OLD-RECEIPT` 和 `LEGACY-UNMAPPED` 分别展示明确退役、历史归属未知和范围外记录。

`audit` 和 `run` 在 `counts.required` 输出必验总数、各覆盖状态以及各执行状态数量，包括零计数。`audit` 的必验执行全计为 `NOT_RUN`。必验人工项在 `run` 选中后计为 `MANUAL_PENDING`。`counts.other` 单列可选和历史等条目。范围不可读取时保留未知，输出没有计数。

## 随需求更新

- [scope.json](scope.json) 是样例项目的当前验收范围，由规格或验收负责人维护。`required` 和 `optional` 项含 `revision`、`method` 和预期行为 `expect`。`retired` 项保留 ID，`unknown` 用于待核实的历史项。接入时使用或提取自项目已有范围来源。例如，配送规格 `REQ-SHIPPING` 的已确认验收项 `AC-01` 映射到 `CHECKOUT-FREE` r1。
- [checks.json](checks.json) 用场景 ID 和验收版本映射既有测试。自动化项填写 `module.Class.test_method`。脚本读对应的测试模块，可在 `assertion_inputs` 中列出同目录树下的断言 helper、运行配置或其他影响判据的文件。人工项填写观察角色、步骤和前提 `procedure`。执行结果在本轮输出和既有验收证据中记录。
- 变更后先跑 `audit`。新必验 ID 没有用例时显示 `missing`，映射旧验收版本时显示 `stale`。当前预期、命令、断言文件或人工步骤与已确认的输入不同会显示 `drift`。先读实际断言。需要核对新指纹时，在隔离副本暂填 `observed_fingerprint`，通过同一 `run --case` 入口先核对可控错误确实使该用例失败，再恢复正确输入核对通过。例如把免运费条件暂改为大于 50，指定用例应失败。人工项核对步骤可执行且操作者明确。完成复核后在正式映射中登记 `reviewed_fingerprint`，分别运行覆盖和执行检查。

指纹用于提示文件或命令发生变化。Python 源文件统一比较 LF 换行，其他断言数据按原始字节比较。项目需要选全断言依赖，并通过失败对照核对行为。只读审计会检查同名包冲突。运行时，独立子进程在执行测试体前核对模块的解析路径、源码指纹，以及用例类和方法是否来自已检查的模块。将类或方法从别处重导出时，改用实际定义它的模块作为选择器。路径或来源不符记为漂移。结构化结果核对用例 ID 和一次实际通过，跳过或空跑保持未跑。人工覆盖就绪仍需要用项目既有证据记录真人结果。
