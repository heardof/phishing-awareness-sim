# HTML 邮件客户端兼容性指南

本指南针对本 Skill 的约束：单个 HTML 文件交付、CSS 写在 HTML 内、关键样式内联、无外部资源、使用基础表格布局。不同邮件客户端的支持存在差异，因此采用渐进增强，而不是假定所有客户端都支持相同 CSS。

## 1. CSS 写在哪里

允许两种形式：

1. 元素内联 CSS：\`style="..."\`，关键样式优先使用这种形式。
2. HTML 内嵌 CSS：放在 \`<head>\` 内的 \`<style type="text/css">\`，用于有限的类规则和响应式增强。

禁止外部 CSS 文件、\`<link rel="stylesheet">\`、\`@import\`、\`@font-face\`、CSS \`url()\`、外部字体、第三方图标库、脚本、SVG、Base64、远程图片和跟踪像素。

Gmail 官方支持内联 \`style\` 和 \`head\` 内的 \`<style>\`，但会清理不支持的 CSS。所有 \`<style>\` 块必须放在 \`<head>\`，总字符数不超过 16,384，语法必须有效；Gmail 会移除外部样式表、\`@import\` 和 \`@font-face\`。参见 [Gmail CSS support](https://developers.google.com/workspace/gmail/design/css)。

## 2. 推荐的渐进增强方式

- 布局、字体、颜色、边框、内边距等关键样式直接写在元素的 \`style\` 属性中。
- \`<style>\` 只增加少量类规则和移动端媒体查询。
- 当 \`<style>\` 被剥离时，正文仍然能完整阅读，表格仍然能看到，链接仍然可用。
- 不把任何内容隐藏到必须依赖 CSS 才能显示的状态。
- 不依赖伪元素绘制图标；图标优先使用 HTML 表格像素绘制或文字符号。
- CSS 媒体查询只作为增强，不作为内容呈现的前提。

### 安全示例

\`\`\`html
<head>
  <meta charset="UTF-8">
  <style type="text/css">
    @media screen and (max-width:600px) {
      .mail-container { width:100% !important; }
      .mobile-stack { display:block !important; width:100% !important; }
    }
  </style>
</head>
<body>
  <table class="mail-container" role="presentation" width="640"
         style="width:640px;max-width:100%;">
    <tr><td style="padding:18px;font-size:14px;color:#333333;">
      关键内容不依赖媒体查询也可正常阅读。
    </td></tr>
  </table>
</body>
\`\`\`

## 3. 客户端差异和退化策略

| 客户端 / 环境 | 注意事项 | 本 Skill 的策略 |
|---|---|---|
| Gmail 网页版 / Gmail 应用（Google 账号） | 支持内联样式和部分 head 样式、选择器及媒体查询；不支持的规则可能被清理 | 用受控 CSS 子集；关键样式仍内联 |
| Gmail 移动应用中的非 Google 账号 | 部分场景会移除 head 样式和媒体查询 | 不依赖 \`<style>\` 才能阅读 |
| Outlook Classic（Windows） | Word 渲染引擎，对 CSS、边距和背景支持较受限 | 嵌套表格布局；把间距放在 \`td\` 的 padding；使用不透明背景色 |
| 新版 Outlook / Outlook 网页版 | 与 Classic 的渲染路径不同，效果可能更接近现代浏览器 | 单独预览验证，不以 Classic 结果代替 |
| Apple Mail / iOS Mail | 通常具备较现代 CSS 能力，但深色模式和设备宽度会影响展示 | 检查浅色/深色模式和窄屏 |
| Yahoo / 其他 Webmail | 选择器和 CSS 支持各异 | 以基础 HTML、表格和内联样式作为回退 |

Microsoft 文档指出 Outlook Classic 对通用 margin/padding 的处理存在差异，推荐在定义布局的表格 \`td\` 上使用 padding。参见 [Microsoft Outlook rendering troubleshooting](https://learn.microsoft.com/en-us/troubleshoot/dynamics-365/customer-insights/journeys/email/email-troubleshoot-rendering)。

NSW Email Toolkit 建议在 Outlook 桌面版、Gmail 网页/移动端、Apple Mail、Outlook.com、Yahoo Mail 等环境做测试；邮件客户端并不存在统一的 HTML/CSS 渲染标准。参见 [NSW Email Toolkit](https://email.digital.nsw.gov.au/development/best-practices)。

## 4. 稳妥的 CSS / HTML 技巧

| 目标 | 推荐方式 | 避免依赖 |
|---|---|---|
| 页面排版 | table / tr / td | Flexbox、Grid |
| 内容宽度 | 600–640px 表格宽度 + 100% 回退 | 只依赖 max-width |
| 间距 | td 的 padding | 复杂 margin 折叠 |
| 背景 | 不透明纯色和 bgcolor 回退 | 背景图、透明背景 |
| 分隔线 | 1px 表格单元格或边框 | 伪元素 |
| 图标 | HTML table / 文本符号 | 图标字体、SVG、CSS mask |
| 移动端 | 基础单列回退 + 简单 max-width media query | 必须媒体查询才能显示 |
| 字体 | 系统字体回退栈 | 外部字体 |
| 长编号/标识 | 可换行的文本、必要时 word-break | 不可断行的长串 |
| 数据表 | th / td / scope | 只用粗体模拟表头 |

## 5. 可访问性

- 内容阅读顺序必须自然，不能依赖视觉位置理解逻辑。
- 布局表格使用 \`role="presentation"\`。
- 真正的数据表格不要设置 \`role="presentation"\`；使用 \`<th scope="col">\` 说明列标题。
- 图标如果只是装饰，可使用 \`aria-hidden="true"\`，同时以文本表达其含义。
- 不依赖颜色单独传达状态。
- 正文链接使用明确的文字，不要只写“点此”。
- 颜色对比度建议至少达到普通文字 4.5:1，大字可使用 3:1。
- 重点内容必须是实际文本，不能只靠图片或装饰图形表达。

参考：[Commonwealth email accessibility guidance](https://accessibility.mass.gov/training/emails-newsletters/)。

## 6. 深色模式

邮件客户端可能自动反转或重映射文字和背景颜色，处理方式因客户端、操作系统和账户而异。

- 不要假定深色模式 CSS 在所有客户端生效。
- 不使用几乎不可辨认的浅灰文字。
- 边框和浅色表头不能成为唯一的信息区分方式。
- 表格内容即使背景色改变，也必须保持清楚。
- 必须检查浅色和深色模式截图。

## 7. 测试矩阵

| 测试环境 | 必查内容 |
|---|---|
| 桌面邮件 Web 端 | 宽度、表格、边框、段落间距 |
| Outlook Classic（可用时） | td padding、列宽、字体和行高 |
| Outlook Web / New Outlook | CSS 结构和表格 |
| Gmail Web | head style 清理、字体和表格 |
| Gmail Mobile | 窄屏和账号类型差异 |
| Apple Mail / iOS | 窄屏、深色模式 |
| 深色模式 | 文字对比度、表头和链接 |

本仓库的自动校验器只验证 HTML/CSS 安全子集与结构，不等于真实客户端渲染验证。没有实际客户端截图或专业预览工具结果时，不得声称完成了 Outlook/QQ/Gmail 的视觉兼容认证。
