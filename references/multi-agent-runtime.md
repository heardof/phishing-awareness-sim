# 跨平台专家评审与可选 CLI 运行指南

## 首要原则：Skill 对话内使用不需要 API Key

本项目的核心交付物是平台无关的 Markdown Skill 与参考手册。安装到 ChatGPT、Claude、Gemini、Copilot、IDE Agent 或其他支持自定义指令/Skill 的平台后，应由**当前宿主平台**提供模型推理、搜索和工具权限。

用户直接在 AI 对话中要求使用 Skill 时：
- 直接在当前对话执行任务，不要求用户打开终端、安装 Python 或配置 `OPENAI_API_KEY`。
- 不尝试让 Skill 访问宿主平台不可用的私有 API 或隐藏会话凭据。
- 需要搜索时，调用宿主平台提供的搜索/浏览工具；若没有，则说明未进行实时网页检索。
- 需要文件或 HTML 检查时，优先使用宿主平台可用的文件/代码工具；若没有，则完成静态审阅并说明检查范围。

## 多 Agent 能力适配

每次运行先检查宿主平台实际提供的能力，不假定所有平台都有同样的工具。

| 宿主平台能力 | 执行方式 | 必须如何标注 |
|---|---|---|
| 原生子 Agent，支持独立上下文和并发 | 1 个主设计 + 6 个独立评审 Agent；能并发则并发 | `native_subagents_parallel` |
| 原生子 Agent/独立会话，但不支持并发 | 分开运行六个独立评审上下文 | `native_subagents_sequential` |
| 只有单模型，没有独立 Agent 调度 | 主设计后，按六个专家视角分别复核 | `single_model_multi_perspective`，明确“非独立 Agent” |
| 用户主动要求外部 CLI | 使用与 CLI 对应的模型服务适配器 | `external_cli`，注明服务商及费用要求 |

无论模式如何，不能虚构 Agent 数量、并发情况、网页检索、测试结果或外部工具调用。六个专业视角的内容、安全硬门槛和 100 分评分结构不变。若某项能力不可用，完成可完成部分并透明说明，不因缺少 OpenAI API Key 而阻断宿主平台内的 Skill 使用。

## 可选 CLI：OpenAI Agents SDK 适配器

以下步骤**仅适用于主动选择在本地或自有服务器运行 `scripts/run_expert_panel.py` 的用户**。这不是 ChatGPT/其他 AI 对话内使用 Skill 的配置流程，也不是跨平台 Skill 的强制依赖。

### 环境要求
- Python 3.12。
- `requirements-agent-runtime.txt` 中的 OpenAI Agents SDK。
- 当前 OpenAI API 项目已开通、可通过 API 调用的模型及 API Key。
- API Key 与 ChatGPT/其他聊天产品订阅分开管理；具体费用以服务商 API 项目为准。

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-agent-runtime.txt
$env:OPENAI_API_KEY = "你的 API Key"
$env:OPENAI_MODEL = "你的 API 项目已开通的模型"
```

### 运行

准备 UTF-8 的 `brief.md`，描述演练批准情况、目标范围、收件人岗位、学习目标、组织控制的发件身份类别及获批训练入口。不要包含真实员工个人资料、密码、验证码、会话令牌、银行卡资料或未获批准的内部机密。

```powershell
python scripts/run_expert_panel.py --dry-run
python scripts/run_expert_panel.py brief.md
```

常用参数：

```powershell
python scripts/run_expert_panel.py brief.md --model "API 项目已开通的模型" --max-review-rounds 2 --max-concurrency 6
python scripts/run_expert_panel.py brief.md --no-web-research
```

### 输出与状态
输出目录默认为 `outputs/expert-panel/<UTC时间>/`，包括任务简报、设计稿、各轮评审、最终 HTML 及 JSON/Markdown 报告。

- `REVIEW_READY_FOR_PREPARATION`：六份独立审查完整、总分至少 85、各维度达到门槛且安全审查放行；不代表邮件已获准发送。
- `REVISION_REQUIRED`：质量评分或单项分数未达标。
- `BLOCKED`：安全否决、关键问题、专家缺失、调用失败或 HTML 校验失败。

### Key 与隐私
- 不要将 API Key 写入 Git、Skill、脚本、任务简报或日志；仅使用当前进程环境变量或安全凭据管理器。
- 任一评审 Agent 失败时，整个评审轮次失败关闭，不使用不完整意见伪装通过。
- 运行器默认关闭 tracing；模型 API 仍需接收完成任务所需的内容。
- CLI 运行器只生成和审查内容，不投递邮件、不访问邮箱、不导入收件人列表。
- 其他服务商或 Agent 平台应提供独立适配器；不得把其凭据要求写成通用 Skill 的必需配置。

## OpenAI CLI 适配器参考
- Agents SDK 安装与快速开始：https://openai.github.io/openai-agents-python/quickstart/
- 多 Agent 编排：https://openai.github.io/openai-agents-python/multi_agent/
- 结构化输出：https://openai.github.io/openai-agents-python/agents/
- 模型超时与设置：https://openai.github.io/openai-agents-python/models/
- 隐私与 tracing：https://openai.github.io/openai-agents-python/config/
