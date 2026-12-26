# 多 Agent 实际运行指南

## 架构

本运行器使用 OpenAI Agents SDK 创建真实独立 Agent，不是把单个模型按顺序换角色：
- 1 个主设计 Agent：生成 DesignPackage，并根据评审反馈修订。
- 6 个独立专家评审 Agent：场景总设计、社会工程行为、企业业务流程、商务邮件视觉、员工受众与安全意识、信息安全治理。
- 六个审查 Agent 通过 asyncio.gather 并行运行；默认并发数为 6。
- 每个 Agent 使用独立的系统指令与结构化输出；失败最多重试一次。
- 评分由本地确定性代码计算；安全治理 Agent 有独立否决权。
- 最高执行 2 轮评审；未达到门槛时，由主设计 Agent 修订后重新并行审查。

运行器只生成和审查内容，不发送邮件、不创建真实链接、不访问邮箱、不导入收件人列表。最终报告始终写入 send_authorized=false。

## 环境要求

- Python 3.12（CI 使用）。
- OpenAI Agents SDK：openai-agents==0.30.0。
- 可调用所选模型的 OpenAI API Key。ChatGPT 订阅和 API 计费独立；Agent 并发会产生多次模型调用费用。
- 默认模型：gpt-6.3-astra；可通过 OPENAI_MODEL 或 --model 指定项目已开通的模型。

## Windows PowerShell 安装

在仓库根目录执行：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-agent-runtime.txt
```

配置 API Key（只放在当前终端环境变量，不要写入仓库、脚本、任务简报或提交记录）：

```powershell
$env:OPENAI_API_KEY = "你的 API Key"
$env:OPENAI_MODEL = "gpt-6.3-astra"
```

先做不调用 API 的检查：

```powershell
python scripts/run_expert_panel.py --dry-run
```

准备 UTF-8 的 brief.md，描述演练批准情况、目标范围、收件人岗位、学习目标、组织控制的发件身份类别及获批训练入口。不要包含真实员工个人资料、密码、验证码、会话令牌、银行卡资料或未获批准的内部机密。

启动真实多 Agent 流程：

```powershell
python scripts/run_expert_panel.py brief.md
```

常用参数：

```powershell
python scripts/run_expert_panel.py brief.md --model gpt-6.3-astra --max-review-rounds 2 --max-concurrency 6
python scripts/run_expert_panel.py brief.md --no-web-research
```

## 输出

默认写入 outputs/expert-panel/<UTC时间>/：
- brief.md：任务简报；
- draft-round-0.json：首版设计包；
- review-round-1.json：第一轮六份独立专家评审及确定性评分；
- draft-round-1.json：如需修订，保存完整修订稿；
- review-round-2.json：第二轮并行复评（如启用）；
- email.html：最终候选 HTML；
- report.json / report.md：分数、专家意见、安全否决原因和 HTML 校验结果。

状态：
- REVIEW_READY_FOR_PREPARATION：六个独立审查结果齐全、总分至少 85、各维度过最低分且安全审查放行；这仍不等于获得邮件发送授权。
- REVISION_REQUIRED：质量评分或单项分数未达标。
- BLOCKED：安全否决、关键问题、专家缺失、调用失败或 HTML 校验失败。

## 失败与隐私

- 任一评审 Agent 失败，整个评审轮次失败关闭，不使用不完整意见伪装通过。
- 默认关闭 Agents SDK tracing，避免简报/邮件正文额外写入 trace；模型 API 仍需接收完成任务所需的内容。
- 不要把真实个人信息、凭据或内部未公开机密放入 brief.md；优先使用经批准的抽象流程与虚构样例。
- 多 Agent 并行调用会增加 API 用量。使用 --max-concurrency 可以限制同时运行的审查 Agent 数量。
- 运行器永不投递邮件；正式投递必须另走组织审批与组织批准的邮件平台。

## 官方文档

- Agents SDK 安装与快速开始：https://openai.github.io/openai-agents-python/quickstart/
- 多 Agent 编排：https://openai.github.io/openai-agents-python/multi_agent/
- 结构化输出：https://openai.github.io/openai-agents-python/agents/
- 模型超时与设置：https://openai.github.io/openai-agents-python/models/
- 隐私与 tracing：https://openai.github.io/openai-agents-python/config/
