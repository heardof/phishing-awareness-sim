# phishing-awareness-sim

面向企业内部、经正式授权的全员安全意识演练邮件生成 Skill。

## 强制规则

- 默认面向全体员工。
- 每封邮件必须独立调研样式、生成独立 Style Specification 并重新编写 HTML；不复用通用模板。
- 默认采用简洁、自然的普通邮件排版，不制作花哨的营销页或仪表盘。
- 邮件 Subject 只放在独立主题字段，正文不得重复主题或添加标题；正文禁止使用 h1-h6，从称呼或自然开场直接开始。
- 禁止生成“品牌/活动名称 + 平台/服务副标题 + ‘待确认’状态标签”式顶部组合标头；用户指出的整块示例必须整体省略，不得换名或换布局复现。
- 不自动在 HTML 正文中添加“外部邮件提醒”横幅或“切勿提供账号密码”提示；但必须原样保留邮件客户端/网关自动注入的安全提示，不得隐藏或规避。
- 可研究真实邮件的通用排版规律，但不得复制真实第三方 Logo、商标、签名、身份或仿冒域名。
- 所有邮件仅由 HTML 和内联 CSS 构成；不加载外部资源。
- 禁止图片、SVG、Base64、Data URI、外部 CSS、外部字体、脚本、表单、iframe 和远程跟踪资源。
- HTML 全程左对齐。
- 链接只允许用户指定的固定形式：`<a href="link">链接文字</a>`，必须原样保留 `href="link"`。
- 不收集真实账号、密码、验证码或其他敏感信息。

## 校验

```bash
python scripts/validate_sim_email.py generated_email.html
python -m unittest discover -s tests -v
```

## 可选表格图案工具

只有当前邮件的独立设计确实需要时才使用。默认不需要 Logo 或图标；图案由 HTML 表格单元格绘制，不使用图片或 SVG。

```bash
python scripts/render_table_icon.py --preset shield
```
