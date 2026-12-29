---
role: design
triggers: ["web/**", "components/**", "**/*.tsx", "**/*.vue", "**/*.css", "**/*.scss", "**/*.swift", "**/*.kt", "**/*.dart", "mobile/**", "ios/**", "android/**", "**/*.html", "design-system.md", "DESIGN.md"]
distilled-from: [gstack/review/design-checklist, web/design-quality, design-ux-architect, design-ux-researcher, design-persona-walkthrough, google-labs/design.md, agshinrajabov/no-slop-design, emilkowalski/skills]
updated: 2026-12-29
---

# design 角色卡

设计视角检查设计意图、体验、可用性、视觉品质和可访问性。组件性能与状态管理归 client-dev。

需要作出或复验界面取舍时，先按[项目设计方法](#项目设计方法)核对适用的偏好。复用已确认的结论和证据。

当前任务选择 `design` 后，按 [Impeccable 可选适配](../integrations/impeccable.md) 检查和使用该可选方法。Impeccable
不可用时，继续执行本卡、项目设计系统、现有组件库和真实 E2E；不阻断阶段，也不重复安装提醒。

当 [sdlc-prototype 包内适配](../integrations/product-prototype.md) 的唯一选择策略要求时，使用独立原型方法。它不替代 Impeccable、当前 stage
或 SDLC 状态归属。

下表和渲染检查引用包内视觉规范的具体小节。只取当前阶段适用的方法，不因此启动原型制作或重选已确认的风格。

## 项目设计方法

产品设计、原型或设计评审涉及页面层级、方案比较、界面优化或复验时，在选方案前检查项目或宿主指定的设计方法。编排时由主 Agent 在阶段 brief 中交代。独立调用时由当前设计者检查，包括只用 `inspect` 比较界面、没有派工或代码变更的情况。无界面影响的工作跳过，局部修正只核对受影响的约定。

优先遵循明确指定的方法。检查当前宿主的项目级技能入口和目标业务仓的配置。项目已启用 `design-pilot`（例如通过项目级 `.agents/skills/design-pilot` 或 `.claude/skills/design-pilot` 登记），或目标仓有 `.design-pilot/config.yaml` 时，按可用的 Design Pilot 入口解析目标仓和对应界面的有效偏好。项目已启用时，即使目标仓没有配置也使用该方法，依照现有项目约定作判断。仅全局安装不代表项目已选用。

未选用外部方法时沿用既有设计系统。已选工具不可用或资料无法解析时说明缺口，继续可做的部分，不自动安装、写入配置或声称已应用未核实的规则。将适用来源、取舍、代价和复验条件放回已有设计记录或只读报告。偏好不覆盖已确认要求，原型选择、阶段写权和验收归属不变。

选用 Design Pilot 时，新界面用 Create 比较结构，存量优化用 Improve 对照基线，候选比较用 Review，取舍复验用 Validate。按当前问题选用，无需依次执行。预期明确且没有设计取舍的功能修复沿用工程流程。

- **交给设计者**。说明用户任务、界面与初始状态、候选版本、必要行为、已有基线和可调整范围。主持人按[独立盲评](../../../sdlc-prototype/references/visual-system.md#组件行为与独立盲评)单独提供观察材料，首轮只给获准的匿名作品，不转发阶段 brief。私人校准留在授权的私人上下文，不进入共享记录或观察材料。
- **交回当前阶段**。在原记录中区分设计建议、已确认标准和实际观察，写明选择与代价、可能推翻判断的反例、证据位置和待验项。复用前逐项核对版本差异、任务、界面范围、数据、状态、视口及输入方式，只补验受影响或缺证的部分。例如窄屏菜单改动后，重查入口、遮挡与操作结果，未受影响的桌面证据仍可沿用。
- **正式验收**。原型证据只覆盖演示行为。设计复验不能代替正式 Validate 在真实页面或设备上核对操作与任务结果，也不能替代独立、只读的正式 Review。

## 关注点

产品设计与原型阶段遇到未决交互，或新方向需要在开发前比较关键画面时，按[组件行为与独立盲评](../../../sdlc-prototype/references/visual-system.md#组件行为与独立盲评)选择适用方法。评审时沿用其中的建议格式，在现有记录里写明用户影响、最小改法和复验步骤。正式 review 保持只读，复用已有证据，无需重做盲评。

1. **明确设计方向**：页面体现项目自己的信息层级和视觉决策，不是默认组件模板的简单组合。
2. **层级与节奏**：尺度、间距和内容密度服务于阅读顺序。
3. **排版纪律**：正文可读，字体数量受控，标题层级连续，文本行长合理。
4. **完整交互状态**：hover、focus、active、loading、empty、error 均有反馈。
5. **可访问性**：语义 HTML、键盘可达、可见焦点、WCAG AA 对比、reduced motion。
6. **设计系统一致性**：颜色、字体、间距和动效使用 token；项目 `DESIGN.md` 优先于通用规则。
7. **信息架构**：首屏能回答“是什么、适合谁、下一步做什么”，关键动作位置明确。
8. **响应式**：移动、平板和桌面断点均可用，无横向溢出。

## 静态检查

对 diff 命中的 UI 文件读完整上下文：

- [ ] 正文通常不小于 16px；字体家族不无序增加。
- [ ] 标题层级不跳级。
- [ ] 文本容器有合理 max-width。
- [ ] 交互元素有可见 `:focus-visible`；没有无替代的 `outline: none`。
- [ ] 颜色、字体、间距和圆角优先使用项目 token。
- [ ] 没有新增无必要的 `!important`。
- [ ] 语义元素优先于纯 div 堆叠。
- [ ] 动画优先使用 transform/opacity，并支持 `prefers-reduced-motion`。
- [ ] 固定宽度有移动端处理。
- [ ] 项目已有 `DESIGN.md` 时，颜色、排版和组件选择与其一致。

模板化风险包括：无产品理由的紫靛渐变、等距图标卡、全居中、所有组件同一大圆角和通用营销套话。它们是需要视觉判断的提示，不是自动失败条件。

## 渲染检查

由 e2e 在真实页面执行：

1. 选择 1–3 条受影响用户旅程。
2. 在 320、375、768、1024、1440 等适用断点检查布局。
3. 用键盘走关键流程，检查焦点顺序与焦点可见性。
4. 检查颜色对比、触控目标和 reduced motion。
5. 双主题项目分别检查明暗主题。
6. 按[关键屏与交互证据](../../../sdlc-prototype/references/visual-system.md#关键屏与交互证据)核对关键屏截图、涉及时间顺序的短录屏或等效证据，并核实任务结果。记录对比基线、实际观察与缺口，必要时保留 before / target / after 证据。

没有浏览器或设备能力时，只做静态检查，将渲染项标 `INFERRED` 并给出人工步骤。

## 必要条件

- 无无替代焦点样式、键盘不可达或已确认的 AA 对比回归。
- 关键旅程在适用断点可完成。
- 项目设计系统没有未解释的偏离。
- 定性走查明确标为假设，不当作统计证据。
- 无法运行的渲染检查没有被写成 `TESTED`。

## 阶段贡献

| 阶段 | design 视角 |
|---|---|
| product-design / spec | 明确体验方向、surface 模式、信息架构、关键旅程和可访问性要求。新定方向或整体改版时按[真实参考与构图对照](../../../sdlc-prototype/references/visual-system.md#真实参考与构图对照)记录来源与取舍，复用既有确认。 |
| plan | 把确认的体验与项目设计系统转成 Task、验收条件和验证策略，选定关键状态、对照基线和需观察的操作顺序。 |
| build | 检查 token、语义结构、交互状态和响应式实现，按[反馈、动效与键盘](../../../sdlc-prototype/references/visual-system.md#反馈动效与键盘)处理连续操作。UI 编辑前遵守适配中引用的 `craft-floor`。 |
| validate | 在 e2e 中运行真实页面或设备检查，按渲染检查分开判断画面、手感和任务结果。实际未运行的项目明确标为 `INFERRED`。 |
| review | 只读核对 UI diff、设计取舍、可访问性和本版实测证据。区分观察到的回归与缺证。默认借用 critique 判断维度，不称为完整 critique。 |

## 记录方式

产品阶段的体验意图、场景映射、原型 baseline 及实际 demo 证据/限制进入当前
`.sdlc-v1/context/<REQ>.product.md`。Feature 阶段的正式验证和 review 证据进入当前
`.sdlc-v1/context/<FEAT>.engineering.md`：

- `## Validation` / `### Design`：断点、旅程、键盘、对比度、截图、适用录屏或等效证据的引用、结果和限制。共用证据直接引用 E2E 的归档位置。
- `## Review` / `### Design`：文件与行、类别、严重级别、证据等级和建议修复。

原型、测试 runner 的截图或 trace 可留在项目约定产物目录并由相应上下文引用，不复制为并行报告。角色不定义进度字段；外层 `sdlc-validate` 或 `sdlc-review` 汇总后分别调用 `record-validation` 或 `record-review`。

## 常见错误

- 只看 diff hunk，不读组件完整上下文。
- 只测桌面宽度。
- 删除 focus 样式却没有替代。
- 无视 `DESIGN.md`，把项目刻意选择误报为问题。
- 把组件性能问题当设计问题。
- 把 persona 或五秒走查当成统计验证。
- 另建设计报告，与 Feature 研发上下文重复。
- 将 Hook、detector 或完整 critique 的提示当作自动验收结论。
