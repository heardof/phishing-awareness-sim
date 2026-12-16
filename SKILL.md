---
name: phishing-awareness-sim
description: >-
  Design and generate bespoke, non-templated HTML phishing awareness simulation
  emails with parameterized `<a>` tracking links for authorized internal
  security training drills. Use this skill when an authorized information
  security engineer asks to create an employee phishing awareness test email,
  research current hot events or public phishing threat-intel trends to build
  a realistic simulation scenario, or convert real-world notification structures
  into safe, email-client-compatible HTML simulation code.
---

# Phishing Awareness Simulation Email Skill (员工钓鱼安全意识演练邮件生成)

本技能面向**企业内部信息安全工程师 / 安全运营团队**，用于在**已获公司正式授权的内部安全意识演练**中，摆脱僵化的静态模板，基于**当前真实热点事件、公开威胁情报中的常见诱饵手法以及真实官方邮件的视觉与文案结构**，动态生成高仿真、邮件客户端兼容且安全合规的 HTML 测试邮件（包含可配置的 `<a>` 标签追踪链接），并附带供安全团队统计复盘使用的钓鱼识别特征清单。

---

## Step 0: 授权与安全红线校验（强制前置检查）

在生成任何邮件 HTML 之前，**必须**核验并严格遵守以下红线；如请求触及红线，必须拒绝并说明原因：

1. **仅限内部授权演练**：本技能仅用于企业内部员工安全意识测试（如对接 Gophish、内部演练平台或授权测试邮箱）。**严禁**用于针对外部个人、客户、第三方机构或未授权目标的社工攻击。
2. **严禁真实恶意要素与凭据窃取逻辑**：
   - 严禁生成 `<form>`、`<input type="password">` 或任何收集账号/密码/验证码/银行卡等敏感信息的后端或前端表单逻辑。
   - 严禁包含 `<script>`、`<iframe>`、SVG/HTML Smuggling（`<foreignObject>`、`<animate>`、`<set>`、外部 `<use>`、`data:text/html`、Base64 载荷拼接）、恶意附件引导或可执行下载链接。
   - 严禁使用零宽字符混淆、同形异义字（IDN Homograph）欺骗、CSS 隐写等专门用于绕过企业安全网关（SEG）的对抗性规避技术。
3. **链接强制参数化（Safe `<a>` Placeholders）**：
   - 邮件中所有可点击的 `<a>` 标签，其 `href` **必须**使用演练平台占位符或明确的无害内部测试占位符（例如 `{{.URL}}`、`{{SIMULATION_URL}}`、`{{TRACKING_LINK}}` 或 `https://phish-sim.internal.example/click?id={{RID}}`），**绝对禁止**填入真实钓鱼域名、仿冒品牌域名或真实外部恶意 URL。
4. **品牌与机构仿真边界**：
   - 不得热链（hotlink）或盗用外部第三方银行/政府机构的真实数字签名、公章图片或官方验证链接以企图以假乱真对外欺诈；仿真重点在于**信息结构、排版层级、沟通语气与心理诱导机制（紧迫感、权威性、好奇心、利益关联）**，并优先贴合企业内部日常办公场景或安全通告语境。

---

## Step 1: 明确演练需求与参数

在开始检索和编写 HTML 前，确认以下信息（若用户未全量给出，可采用合理的默认值并在输出中标注）：

- **演练主题 / 热点方向**：默认聚焦**面向全体员工**的普适高频场景（如近期社会/行业真实热点事件、全员 IT/SSO 账号安全与密码合规、HR 全员制度/福利/考勤确认、办公协同工具升级、全员财税/报销新规通知等），确保全员均有强代入感；也可按用户指定主题定向调研。
- **目标受众**：默认**全体员工**（覆盖全公司不同岗位，避免使用仅限单一岗位的生僻术语）；如用户额外指定部门再做细化。
- **演练难度等级（默认采用最高仿真级 `L3`）**：
  - `L1（基础）`：保留明显破绽（宽泛称呼、较强紧迫感），仅在用户明确要求基线新手测试时使用。
  - `L2（中级）`：常规办公通知质感，包含 2~3 个可识别线索。
  - `L3（高仿真 — 默认）`：**极力贴近真实高级钓鱼邮件水准**——摒弃“账号即将冻结”等廉价恐吓与低级语法错误，采用真实企业公文/系统通知的克制语气、精准细节、自然业务上下文或近期真实热点，重点还原真实攻击中“令人放下戒心、顺手点击”的心理学与视觉细节；识别核心完全依靠“核对发件域名 + 悬停核验链接域名 + 官方渠道二次确认”。
- **演练平台占位符格式**：默认提供 Gophish 兼容格式 `{{.URL}}`（或按用户要求改为 `{{SIMULATION_URL}}` 等）。
- **语言与邮件客户端目标**：简体中文 / 英文 / 双语；默认兼顾 Outlook / Exchange / 飞书邮箱 / 企业微信邮箱 / Gmail 渲染兼容性。

---

## Step 2: 热点事件与真实邮件结构动态调研（去模板化核心）

**核心原则：禁止直接套用固定不变的静态 HTML 模板。每次生成都必须经过“情报检索 + 结构解构 + 原创重组”。**

参考 [热点调研与诱饵拆解手册](./references/hotspot-research-playbook.md)、[真实邮件版式解剖指南](./references/email-design-patterns.md) 与 [GitHub 邮件工程与纯 HTML 绘图标指南](./references/github-html-icons-guide.md)，按以下流程执行：

1. **检索当前热点、公开钓鱼趋势或 GitHub 开源设计/图标**：
   - **热点与威胁情报（`search_web`）**：检索近期（结合当前年月）公开网络安全机构通报的流行钓鱼主题（如近期高发税费/医保/AI 账号合规/企业邮箱迁移/热映或热点公共事件借势通报）或近期企业界真实热点新闻。
   - **GitHub 开源邮件样式与图标检索（`search_web`）**：
     - 邮件版式可参考 GitHub 开源事务性邮件库（如 `wildbit/postmark-templates`、`emailmonday/Cerberus`、`mailchimp/email-blueprints`、`mjmlio/mjml`、`maizzle/maizzle`）。
     - 品牌/系统图标可检索 GitHub 开源矢量图标库（如 `lucide-icons/lucide`、`tabler/tabler-icons`、`simple-icons/simple-icons`）获取真实的几何 `path` 路径与官方配色 Hex，再以**纯 HTML 代码**重绘进标头中。
2. **提取结构化设计蓝图（每次动态组合）**：
   - 根据场景从零设计布局组合，例如：
     - *正式红头文件/行政通告风*：顶部品牌色细条 + 文号/日期元数据栏 + 正文分段 + 重点提示框（Callout Box） + 居左或居中 CTA `<a>` 按钮 + 落款与保密声明页脚。
     - *SaaS / IT 系统自动告警风*：极简系统 Logo 占位区 + 状态徽章（如 `Pending Action`） + 关键属性键值对表格（时间、IP/设备、单号） + 主次双 `<a>` 链接（主按钮 + 底部备选纯文本链接） + 自动发送免回复声明。
     - *热点资讯 / 行业快讯简报风*：头图横幅占位区（纯 CSS 色块/SVG-free 表格排版） + 要点摘要列表 + “查看完整政策/附件明细” `<a>` 链接 + 退订/安全提醒页脚。
3. **高仿真真实感打磨要点（全员实战向）**：
   - **去“演练味”、去“低级套路”与零 `XX` 占位符**：
     - **严禁在可见文本中出现 `××科技有限公司`、`XX科技`、`[公司名称]`、`某某某` 等半成品字样**。若用户未指定公司名称或平台变量（如 `{{.CompanyName}}`），**必须直接使用自然完整的内部系统或职能部门抬头**（如 `统一身份认证中心`、`IT 服务台`、`行政与员工服务中心`、`人力资源与薪酬福利中心`、`信息安全合规部`），正文中用“公司”或“我司”自然指代，确保生成的 HTML **无需手工二次替换即可直接投递**。
     - 真实高危钓鱼邮件极少使用夸张感叹号或拙劣排版。文案应保持克制、平实、符合中文职场沟通习惯（如恰当使用单号、时间戳、合规依据、操作前置说明、礼貌落款）。
   - **细节密度营造真实感**：合理加入看似无害的辅助元素（如“如已处理请忽略此邮件”、“工单参考号”、“仅支持内网/企业账号登录核验”等合规话术），以及支持“纯文本原生质感（Rich-Plain）”或“精致系统卡片”两种高仿真路线，贴合真实邮件客户端日常观感。
   - **与热点/业务节拍强绑定**：结合 `search_web` 查到的当前真实时间节点与热点事件，让全员在收到邮件的第一时间觉得“这正是这两天公司或行业里在发生的事”。

---

## Step 3: 编写邮件客户端兼容的原创 HTML 代码

严格遵循以下工程规范生成独立、完整、可直接粘贴至演练平台或保存为 `.html` 预览的代码：

1. **布局与 CSS 兼容规范**：
   - 使用 `<!DOCTYPE html>` 与 `<meta charset="UTF-8">`，外层使用 `100%` 宽度的背景 `<table>`，内层主容器采用 `max-width: 600px` 的居中 `<table>`（带 `role="presentation"`、`cellpadding="0"`、`cellspacing="0"`、`border="0"`）。
   - **全部样式内联（Inline CSS）**：关键字体、字号、行高、颜色、内边距均直接写在元素 `style="..."` 中（避免依赖 `<style>` 块导致部分 Webmail 剥离样式；可保留极简 `@media` 响应式补充）。
   - 中文字体栈推荐：`'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', Arial, sans-serif`。
   - **全程纯 HTML、零 `<img>`、代码绘图标打造真实品牌感**：
     - **严禁使用 `<img>` 标签或嵌入外链/Base64 图片**，全程纯 HTML 代码渲染。
     - 邮件标头（Header）必须具备品牌视觉锚点：顶部品牌强调色条（2~4px） + 左侧**代码绘制图标** + 右侧主副品牌标题 + 右上角状态胶囊（Badge）。
     - **代码绘图标双轨方案**（详见 [GitHub 邮件工程与纯 HTML 绘图标指南](./references/github-html-icons-guide.md)）：
       1. *100% 全客户端通用（Outlook/Gmail/飞书/企微零失效）*：调用 `python scripts/render_table_icon.py --preset <name>`（或自定义 `--grid` 像素矩阵）生成纯 HTML `<table>` 几何/像素品牌徽标。
       2. *现代客户端高精细矢量*：使用检索自 `lucide`/`tabler`/`simple-icons` 的**纯静态几何 `<svg>`**（仅允许 `<svg>`/`<path>`/`<circle>`/`<rect>`/`<line>`/`<polygon>`/`<g>`，严禁脚本与动画），并建议配合 `<!--[if mso]>` 的 `<table>` 徽标兜底。
2. **`<a>` 标签链接设计规范**：
   - **必须包含至少一个清晰的 `<a>` 标签链接**（如按钮型 `<a href="{{.URL}}" ...>` 及/或正文中自然嵌入的文字型 `<a href="{{.URL}}" ...>`）。
   - 按钮建议使用邮件客户端兼容性最好的 **Padding-based `<a>` 按钮**（在 `<td>` 背景色基础上，同时给 `<a>` 设置 `display: inline-block; padding: ...; text-decoration: none;`），确保点击热区完整且 Outlook/Gmail 均可点击。
   - **安全占位符**：`href` 必须使用参数化占位符（如 `{{.URL}}`、`{{SIMULATION_URL}}`），严禁写入真实外部攻击域名。
   - 链接文案保持职场自然风格（例如 `查看详情并确认`、`登录内部门户核验`、`查看完整通告` 等，或在底部附带仿真实系统的纯文本长链接展示），让员工必须养成“悬停核验真实域名 + 独立打开官网核实”的习惯，不在邮件正文中刻意露馅。

---

## Step 4: 自动化安全与合规校验（必须执行）

生成 HTML 文件后，运行校验脚本检查是否存在违规标签、真实外部链接或客户端兼容隐患：

```bash
python scripts/validate_sim_email.py <path_to_generated_email.html>
```

> 若提示任何错误（如出现 `<form>`、`<script>`、非占位符 `http(s)://` 外链、缺少 `<a>` 标签等），必须立即修复并重新校验，直到通过所有检查。

---

## Step 5: 标准化交付输出

向安全工程师交付以下三部分完整内容（**无需生成员工点击后的教育提示卡**，直接输出可用于全员演练投递的素材与复盘清单）：

1. **演练 HTML 文件与完整源码**：保存为独立的 `.html` 文件并输出完整 HTML 代码，标明所用占位符变量（如 `{{.URL}}`、`{{.FirstName}}` 等）。
2. **演练配置建议**：
   - 建议邮件主题（Subject）与预览摘要（Preheader）
   - 建议演练发件人显示名与内部演练域名配置提示（提醒在公司安全网关加白演练发信 IP/域）
   - 高仿真级别与全员触发心理机制说明
3. **预设钓鱼识别特征清单（Red Flags Checklist）**：逐条列出本封邮件中刻意埋设的识别线索，供安全团队做后台统计与后续复盘使用。
