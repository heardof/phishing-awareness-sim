# phishing-awareness-sim

面向企业内部、经正式授权的全员安全意识演练邮件生成 Skill。

## 强制规则

- 默认面向全体员工。
- 每封邮件必须独立调研样式、生成独立 Style Specification 并重新编写 HTML；不复用通用模板。
- 默认采用专业、克制、有信息层次的邮件排版，不制作花哨的营销页或仪表盘，也不把邮件压缩成只有纯文字。
- 保留有实际信息价值的 HTML 表格、简洁表头、浅色底、细分隔线、适度强调色、粗体字段和普通超链接；多项变更或对照信息优先用表格整理。
- 邮件 Subject 只放在独立主题字段，正文不重复主题、不设置 h1 主标题；可按内容使用 h2-h6 分区小标题。
- 品牌名称、产品/服务副标题、Logo/导航和“待完成”“待确认”“已处理”等状态标签均为可选组件；根据每封邮件的参考样式和真实业务状态决定，不设固定标头或固定开场。
- 不自动在 HTML 正文中添加“外部邮件提醒”横幅或“切勿提供账号密码”提示；但必须原样保留邮件客户端/网关自动注入的安全提示，不得隐藏或规避。
- 默认使用原创、明确虚构且与真实机构可区分的品牌身份；禁止谐音/近音、形近字、单字增删、拼音/英文轻微变体等近似改名。只借鉴行业通用邮件结构，不复制真实 Logo、商标或专属视觉身份。
- 邮件仅由一个 HTML 文件构成，不需要独立 CSS 文件。
- 允许元素内联 CSS，以及放在 head 内、受控安全子集中的 `<style>`；关键样式始终内联，移动端媒体查询仅作渐进增强。
- 通过 `scripts/render_table_icon.py` 使用 HTML 表格像素绘制邮件图标，不加载图标资源。
- 禁止图片、SVG、Base64、Data URI、外部 CSS/字体、CSS `url()`、`@import`、`@font-face`、脚本、表单、iframe 和远程跟踪资源。
- HTML 全程左对齐。
- 链接数量按邮件内容决定：可以没有链接，也可以有多个；如有链接，每一个 `<a>` 都必须原样使用 `href="link"`，链接文字可分别说明各自用途。
- 不收集真实账号、密码、验证码或其他敏感信息。
- 默认生成完整的虚构演练业务记录，不把“[金额]”“[开票日期]”等未替换占位符交付到 HTML；实际业务邮件则只使用用户提供/核实的数据。
- 钓鱼演练不能退化为普通业务通知：必须有明确的 Pretext、Lure、主要心理触发点、Primary CTA、风险识别点、预期安全行为和安全落地反馈。
- 每封邮件必须经过六个专业视角评审，并通过 100 分质量评分（至少 85 分）和独立安全审查硬门槛。
- 发票和费用类邮件应交代业务关联、项目明细、金额口径及税额/合计关系；合成金额必须前后一致。

## 专家化设计与邮件真实度

- [企业信息安全钓鱼演练专家手册](references/enterprise-phishing-expert-playbook.md)：六个专业角色、标准工作流、100 分评审体系、返工与复评门槛。

## 邮件真实度与设计参考

- [虚构化品牌命名手册](references/fictional-brand-naming-playbook.md)：把真实品牌灵感转化为原创虚构名称、字标和视觉方案，避免直接照搬真实机构身份。


- [真实企业邮件内容与结构设计手册](references/realistic-business-email-playbook.md)：业务背景、影响范围、变更表格、时间安排、发票/费用邮件完整性和真实度验收清单。
- [钓鱼演练构成与行为机制手册](references/phishing-simulation-design-playbook.md)：Pretext、Lure、心理触发点、CTA、风险信号、预期安全行为、演练难度和安全反馈。
- [独立邮件样式规范](references/email-design-patterns.md)：每封邮件独立调研、风格分析和 HTML 排版要求。
- [布局多样性手册](references/layout-diversity-playbook.md)：11 类布局家族、组件库、Design Fingerprint 和批量差异规则。
- [HTML 视觉组件库](references/html-component-library.md)：分区标题、表格、说明区、时间表、步骤、原生 HTML 图标。
- [邮件客户端兼容指南](references/email-client-compatibility.md)：内嵌 CSS、Gmail、Outlook、移动端、深色模式和可访问性。
- 批量 HTML 相似度检查：`python scripts/check_email_diversity.py emails/*.html`，拦截换文案不换模板的情况。

## 校验

```bash
python scripts/validate_sim_email.py generated_email.html --subject "本封邮件的 Subject"
python -m unittest discover -s tests -v
python scripts/check_email_diversity.py emails/*.html
```

## 可选表格图案工具

只有当前邮件的独立设计确实需要时才使用。默认不需要 Logo 或图标；图案由 HTML 表格单元格绘制，不使用图片或 SVG。

```bash
python scripts/render_table_icon.py --preset shield
```


## 输出格式硬性要求

- 邮件元数据（类型、发件方、Subject）与 HTML 正文严格分离。
- HTML 正文只包含完整 HTML 文档：从 `<!DOCTYPE html>` 到 `</html>`。
- 禁止把“邮件类型：”“发件方：”“邮件主题：”“HTML 邮件正文：”或“以下是正文”等说明写进 HTML。
- Markdown 的 ```html 围栏仅用于聊天展示，绝不能写入 HTML 文件。
- 用户只要求生成邮件时，Subject 单独展示，HTML 代码块只放纯 HTML；用户要求“只要 HTML”时，只输出 HTML。
- 生成后运行校验器；不通过不得交付。


## 邮件选题关联性

- [邮件选题与收件人关联性手册](references/audience-relevance-playbook.md)：先判断员工为什么会打开、为什么需要点击，再决定是否采用某个主题。
- 全员邮件必须通过关联性评分门槛；与普通员工无关的行业报告、宏观新闻不得直接包装成全员必读邮件。


## 跨平台 AI 执行方式

本仓库是平台无关的 Skill。将 Skill 文件夹安装到支持自定义 Skill/Agent 指令的 AI 平台后，可由该平台直接读取执行；不要求用户安装 Python、不要求配置 OpenAI API Key，也不限定模型厂商。

执行时按平台能力自动选择：
- 平台有原生子 Agent/独立会话：使用其原生能力，分离主设计与六个评审角色；支持并发时并发执行。
- 平台没有独立 Agent：当前模型完成设计后，按六个专家视角分别评审，并明确标注“单模型多视角评审，非独立 Agent”。
- 只有用户主动选择命令行独立运行时，才使用下方可选 CLI 适配器。

### 可选：独立命令行多 Agent 运行器

命令行运行器是额外适配器，不是 Skill 的使用前置条件。它目前基于 OpenAI Agents SDK，因此需要 Python 3.12、安装 `requirements-agent-runtime.txt`，以及当前 OpenAI API 项目可调用的 API Key。ChatGPT 订阅不等同于 API 额度；仅在选择此 CLI 模式时才会产生独立 API 调用费用。

Windows PowerShell 示例（仅 CLI 用户需要）：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-agent-runtime.txt
$env:OPENAI_API_KEY = "你的 API Key"
$env:OPENAI_MODEL = "你的 API 项目已开通的模型"
python scripts/run_expert_panel.py --dry-run
python scripts/run_expert_panel.py brief.md
```

API Key 只能保存在当前终端/安全凭据管理器中，不得写入仓库、Skill、脚本、brief 或提交记录。运行器只生成和评审，不发送邮件。其他平台如需 CLI 适配，应实现各自的模型连接器；不得要求所有平台统一使用 OpenAI API。

## 邮件选题和正文篇幅

邮件主题必须与目标员工的企业工作、企业系统、内部流程或员工服务直接相关；个人消费促销、泛社会新闻、无关行业报告等不适用。全员主题与岗位专属主题必须区分。运行器会在并行专家审查前验证结构化 employee_relevance 声明。

正文默认保持精简：中文 80–180 汉字，英文 50–120 词；超过 300 个汉字或 180 个英文词必须缩短或拆分。不要为了填满页面加入背景、重复内容或装饰模块。详见 [员工关联性规则](references/employee-relevance-policy.md) 和 [精简邮件规范](references/concise-email-policy.md)。
