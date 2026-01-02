# Feature Specification: Claude Code 能力集成

**Feature Branch**: `001-claude-code-integration`
**Created**: 2026-01-02
**Status**: Draft
**Input**: 集成 Claude Code 能力到 ComfyUI-Copilot，实现工作流自动修改、节点安装和调试

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 工作流自动修复 (Priority: P1)

用户在 ComfyUI 中有一个无法运行的工作流，可能是缺少节点连接、参数错误或缺失模型。用户打开 Copilot 对话框，描述问题或直接点击「调试」，系统自动分析工作流错误、读取 ComfyUI 日志、理解问题根因，并自动修复工作流使其能够运行。

**Why this priority**: 这是用户最核心的痛点——工作流难以调试。Claude Code 的代码理解能力可以精确定位和修复问题，这是当前 Agent 无法做到的。

**Independent Test**: 用户导入一个有错误的工作流，点击调试后系统能自动修复并成功运行。

**Acceptance Scenarios**:

1. **Given** 工作流存在节点连接缺失, **When** 用户点击调试按钮, **Then** 系统自动分析并补全缺失连接，工作流可以运行
2. **Given** 工作流存在参数值错误（如模型名不存在）, **When** 用户点击调试, **Then** 系统自动查找可用的替代值并修复
3. **Given** 工作流运行报错, **When** 系统读取 ComfyUI 日志, **Then** 系统能理解错误信息并提供修复方案

---

### User Story 2 - 缺失节点自动安装 (Priority: P2)

用户导入一个工作流，但本地缺少某些自定义节点。系统自动识别缺失的节点，搜索节点仓库，并提供一键安装功能。安装完成后自动刷新 ComfyUI 使新节点生效。

**Why this priority**: 节点安装是工作流运行的前提，很多用户卡在这一步。自动化安装可以大幅降低使用门槛。

**Independent Test**: 导入一个包含未安装节点的工作流，系统能识别并安装缺失节点。

**Acceptance Scenarios**:

1. **Given** 工作流包含未安装的自定义节点, **When** 系统分析工作流, **Then** 系统列出所有缺失节点及其安装来源
2. **Given** 用户确认安装缺失节点, **When** 系统执行安装, **Then** 节点成功安装到 custom_nodes 目录
3. **Given** 节点安装完成, **When** 系统提示用户, **Then** 用户可以选择重启 ComfyUI 或手动刷新

---

### User Story 3 - 自然语言工作流修改 (Priority: P3)

用户用自然语言描述想要对工作流做的修改（如「把分辨率改成 1024x1024」「添加一个 LoRA 节点」「把采样器换成 DPM++ 2M」），系统理解意图后精确修改工作流 JSON，并实时更新画布。

**Why this priority**: 这是 Claude Code 能力的核心体现——理解代码（工作流JSON）并精确修改。用户无需了解节点细节。

**Independent Test**: 用户用自然语言描述修改，工作流按预期更新。

**Acceptance Scenarios**:

1. **Given** 用户有一个正常工作流, **When** 用户说「把采样步数改成 30」, **Then** 相关节点的 steps 参数被修改为 30
2. **Given** 用户请求添加节点, **When** 用户说「添加一个 LoRA 加载器」, **Then** 系统添加正确配置的 LoRA 节点并自动连接
3. **Given** 用户请求删除节点, **When** 用户说「删除 VAE 节点」, **Then** 系统移除节点并清理相关连接

---

### User Story 4 - 日志实时查看与分析 (Priority: P4)

用户可以在 Copilot 界面中查看 ComfyUI 的实时日志输出，系统能够解读日志中的错误信息，并主动提供解决建议。这类似于 Claude Code 查看终端输出的能力。

**Why this priority**: 日志是调试的关键信息来源，打通日志与 Claude 的理解能力形成完整的调试闭环。

**Independent Test**: 工作流执行时用户能看到日志，出错时系统能解释错误原因。

**Acceptance Scenarios**:

1. **Given** 工作流正在执行, **When** 用户查看日志面板, **Then** 能看到实时的执行日志
2. **Given** 执行出现错误, **When** 系统分析日志, **Then** 系统能用通俗语言解释错误原因
3. **Given** 日志中有警告信息, **When** 用户询问, **Then** 系统能解释警告的含义和潜在影响

---

### Edge Cases

- 当节点仓库无法访问时，系统应提示用户检查网络或提供手动安装指引
- 当工作流 JSON 格式损坏时，系统应能检测并提示用户，而非崩溃
- 当同时存在多个同名节点时，系统应询问用户选择正确的版本
- 当 ComfyUI 主进程无响应时，系统应能检测超时并提示用户

## Requirements *(mandatory)*

### Functional Requirements

**核心能力**

- **FR-001**: 系统 MUST 能够读取当前 ComfyUI 画布上的工作流 JSON
- **FR-002**: 系统 MUST 能够修改工作流 JSON 并实时更新画布显示
- **FR-003**: 系统 MUST 能够执行工作流并获取执行结果
- **FR-004**: 系统 MUST 能够读取 ComfyUI 日志并理解错误信息

**节点管理**

- **FR-005**: 系统 MUST 能够识别工作流中的缺失节点
- **FR-006**: 系统 MUST 能够搜索节点的安装来源（GitHub 仓库）
- **FR-007**: 系统 MUST 能够执行节点安装命令（git clone + pip install）
- **FR-008**: 系统 MUST 能够获取已安装节点的元数据信息

**工作流修改**

- **FR-009**: 系统 MUST 能够添加新节点到工作流
- **FR-010**: 系统 MUST 能够删除工作流中的节点
- **FR-011**: 系统 MUST 能够修改节点参数
- **FR-012**: 系统 MUST 能够创建和修改节点间的连接
- **FR-013**: 系统 MUST 在修改前自动保存工作流快照（支持回滚）

**用户交互**

- **FR-014**: 系统 MUST 通过流式响应实时显示处理进度
- **FR-015**: 系统 MUST 自动执行所有修复操作，无需用户逐一确认；系统 MUST 在每次修改前自动保存快照，支持一键回滚
- **FR-016**: 系统 MUST 支持用户用自然语言描述修改意图

### Key Entities

- **Workflow**: 工作流数据，包含节点列表、连接关系、参数配置，以 JSON 格式存储
- **Node**: 工作流中的节点，包含类型（class_type）、输入参数、输出端口
- **Connection**: 节点间的连接，记录源节点ID、源输出索引、目标节点ID、目标输入名
- **Session**: 用户会话，关联工作流版本历史和对话记录
- **Tool**: MCP 工具定义，包含名称、描述、参数 schema、执行逻辑

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 用户导入有错误的工作流后，80% 的常见错误（连接缺失、参数错误）能在 3 轮对话内自动修复
- **SC-002**: 缺失节点的识别准确率达到 95% 以上
- **SC-003**: 节点安装成功率达到 90%（排除网络问题）
- **SC-004**: 自然语言修改工作流的意图理解准确率达到 85%
- **SC-005**: 工作流修改操作的响应时间（首字节）在 2 秒内
- **SC-006**: 用户满意度：70% 的用户认为调试体验比手动操作更高效

## Clarifications

### Session 2026-01-02

- Q: AgentX 集成架构选择？ → A: B - AgentX 嵌入子进程，随 ComfyUI 启动自动拉起
- Q: 自动修复的用户确认策略？ → A: C - 全部自动执行，事后可回滚
- Q: 节点安装后的生效方式？ → A: A - 提示用户手动重启（简单优先）

## Architecture Decision

**集成方式**: AgentX 作为 ComfyUI-Copilot 的子进程嵌入

- ComfyUI 启动时自动拉起 AgentX 子进程
- 通过进程间通信（本地 socket 或 stdin/stdout）
- 子进程可直接访问 ComfyUI 的文件系统、日志、环境变量
- 用户无需额外启动服务，即装即用

**优势**:
- 用户体验最简单（一键启动）
- 日志打通更自然（直接捕获 stdout/stderr）
- Claude 能更好操控 ComfyUI（同一环境）
- 符合 ComfyUI 插件生态习惯

## Assumptions

- 用户已正确安装 ComfyUI 并能正常启动
- 用户网络能够访问 GitHub（用于节点安装）
- ComfyUI API 端口（默认 8188）可正常访问
- 用户拥有足够的磁盘空间安装新节点和模型
