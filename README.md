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
- 获批的内部演练可以模拟真实第三方品牌的邮件正文身份、公开 Logo、产品名称、品牌配色、导航和排版；真实 From/Reply-To/Return-Path、发件域名和邮件认证身份必须由组织控制，不得伪造第三方传输身份或近似域名。
- 邮件仅由一个 HTML 文件构成，不需要独立 CSS 文件。
- 允许元素内联 CSS，以及放在 head 内、受控安全子集中的 `<style>`；关键样式始终内联，移动端媒体查询仅作渐进增强。
- 通过 `scripts/render_table_icon.py` 使用 HTML 表格像素绘制邮件图标，不加载图标资源。
- 禁止图片、SVG、Base64、Data URI、外部 CSS/字体、CSS `url()`、`@import`、`@font-face`、脚本、表单、iframe 和远程跟踪资源。
- HTML 全程左对齐。
- 链接数量按邮件内容决定：可以没有链接，也可以有多个；如有链接，每一个 `<a>` 都必须原样使用 `href="link"`，链接文字可分别说明各自用途。
- 不收集真实账号、密码、验证码或其他敏感信息。

## 邮件真实度与设计参考

- [第三方品牌仿真手册](references/third-party-brand-simulation-playbook.md)：获批内部演练中的真实品牌样式调研、正文身份模拟和投递身份边界。


- [真实企业邮件内容与结构设计手册](references/realistic-business-email-playbook.md)：业务背景、影响范围、变更表格、时间安排、邮件类别和真实度验收清单。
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
