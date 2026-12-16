# GitHub 邮件工程参考库与纯 HTML 代码绘图标指南

本指南指导 Agent 在不依赖任何 `<img>` 标签、不嵌入 PNG/JPG、不请求外链图片的前提下，结合 GitHub 开源邮件工程库与图标库，使用**纯 HTML 代码**绘制具备强烈品牌感与真实系统质感的邮件标头与功能图标。

---

## 一、推荐参考的 GitHub 开源项目

在构思新版式或检索图标路径时，可通过 `search_web` 检索以下 GitHub 开源项目的设计模式或原始矢量路径（SVG `d` 属性与官方色值）：

### 1. HTML 邮件结构与事务性邮件标杆
- **`emailmonday/Cerberus`**：轻量级、免编译框架的纯原生 `<table>` 响应式邮件模式库，适合直接参考其在 Outlook 与 Gmail 中的跨客户端容器与分栏写法。
- **`wildbit/postmark-templates`**：高质感事务性邮件（安全通知、密码重置、账单回执、邀请确认）设计标杆，极佳地示范了留白、主次层级、属性卡片表格与页脚规范。
- **`mailchimp/email-blueprints`**：经典模块化 HTML 邮件结构参考。
- **`mjmlio/mjml` / `maizzle/maizzle` / `react-email`**：现代组件化邮件工程规范，可用于借鉴最新企业级 SaaS 通知的卡片圆角、边框与信息密度。

### 2. 开源图标与品牌矢量路径库（用于代码绘图标）
- **`lucide-icons/lucide`**：2,000+ 极简现代线性 UI 图标（盾牌 `shield`、锁 `lock`、邮件 `mail`、告警 `alert-triangle`、日历 `calendar`、文件 `file-text`、对勾 `check-circle`），基于标准 `24x24` 网格。
- **`tabler/tabler-icons`**：6,500+ 线性/实心图标（含企业协同、财务、政务、系统安全类图标）。
- **`simple-icons/simple-icons`**：CC0 协议的品牌矢量图标与官方标准 Hex 配色参考，可用于为**经授权的内部演练品牌/办公生态场景**检索精确的几何比例与标准色值。

---

## 二、全程纯 HTML、零图片（Zero-`<img>`）双轨绘图方案

由于各邮件客户端对 CSS 和 `<svg>` 的支持程度不同（例如 Outlook 桌面端使用 Word 渲染引擎会忽略复杂 CSS 变形与裸 `<svg>`，而现代 Webmail/Apple Mail 支持 `<svg>`），推荐采用以下**两种纯 HTML 代码绘图能力**（可单独使用，也可通过 MSO 条件注释组合实现全端兜底）：

### 方案 A：纯 HTML `<table>` 像素矩阵 / 几何色块图标（100% 客户端通用）
- **原理**：利用原生 `<table cellpadding="0" cellspacing="0" border="0">` 与 `3px`/`4px` 见方的 `<td>` 单元格填充 `bgcolor` 颜色，在代码中直接“画”出标志性图标或品牌几何徽标（例如四色/双色象限网格、盾牌、信封、品牌首字母徽章）。
- **优势**：**零 `<img>`、零 `<svg>`、零外链请求**；在 Outlook、Exchange、Gmail、企业微信、飞书邮箱、QQ/163 邮箱中**100% 渲染一致且永不被拦截**。
- **生成工具**：可直接运行 [render_table_icon.py](../scripts/render_table_icon.py) 将预设或任意 ASCII 像素矩阵一键转为内联 `<table>` HTML。

### 方案 B：静态精简内联 `<svg>` 矢量标头（现代客户端像素级精致呈现）
- **原理**：从 GitHub（如 `lucide` / `tabler-icons` / `simple-icons`）检索真实图标的 `<svg viewBox="0 0 24 24">` 与 `<path d="...">` 路径，直接内联写入 HTML 标头中，配合精确的圆角色块容器、品牌主文字与副标题分割线，打造与真实官方系统通知无异的品牌 Header。
- **严格安全约束**（与 SVG Smuggling 划清界限）：
  1. 仅允许使用纯静态几何标签：`<svg>`、`<g>`、`<path>`、`<circle>`、`<rect>`、`<line>`、`<polyline>`、`<polygon>`、`<title>`。
  2. **严禁**包含 `<script>`、`<foreignObject>`、`<animate>`、`<set>`、外部 `<use href="http...">`、任何 `on*` 事件属性或 `data:` URI。
- **兼容增强（推荐组合）**：
  - 对全端兼容性要求极高的全员演练：优先用 **方案 A（`<table>` 几何/像素品牌标头 + Monogram 徽章）**，或用 `<!--[if mso]>` 提供纯 `<table>` 标头兜底、非 MSO 客户端展示静态 `<svg>` + `<table>` 组合标头。

---

## 三、如何打造“有真实品牌感”的纯 HTML 标头（Header）

不要只放一行干瘪的文字标题，推荐在标头 `<tr>` 中组合以下 3 层视觉元素：

1. **顶部品牌色强调线（2px~4px）**：在主卡片最上方加入一根企业/系统主题色横条（如 `#1D4ED8` 科技蓝、`#0F766E` 政务/合规青、`#B91C1C` 紧急安全红），瞬间建立视觉锚点。
2. **左侧代码绘图标 + 右侧品牌主副标题**：
   - 左侧：使用 `render_table_icon.py` 生成的 `<table>` 几何徽标，或检索自 GitHub 开源图标库的静态 `<svg>` 放在圆角色块 `<td>` 中。
   - 右侧：主标头（如 `安全运营中心 · 统一身份认证`）加粗，下方紧跟小字英文/部门标识（如 `Enterprise Security & IAM Notification`）。
3. **右上角状态标签（Badge）**：用纯 HTML `<td>` 背景色 + 圆角边框实现轻量状态胶囊（如 `内部合规通知`、`待核验`、`Ref #SEC-2026`），大幅拉升真实系统邮件的既视感。
