# phishing-awareness-sim

面向企业内部、已获正式授权的安全意识演练邮件生成技能。重点是生成多样化、邮件客户端兼容、左对齐且只使用内部模拟链接的 HTML 邮件。

## 安全边界

- 只用于已授权的员工演练范围。
- 不收集真实账号、密码、验证码或其他敏感信息。
- 默认链接占位符为 `{{SIMULATION_URL}}`，应映射到公司控制的内部模拟落地页。
- 不使用公网链接、第三方短链、外部图片、外部字体或外部 CSS。
- 外部邮件场景不得仿冒真实第三方品牌/个人，并且必须保留邮件网关的外部发件提示。
- From、Reply-To 和邮件认证属于邮件头/投递平台配置，不是 HTML 正文的一部分。

## 生成规范

详见 [SKILL.md](SKILL.md) 和 [邮件来源类型与版式设计](references/email-design-patterns.md)。

默认规则：
- 内部系统、内部同事和外部业务来信采用不同的信息结构。
- 不强制使用同一套 Logo、图标、品牌条、状态标签或卡片模板。
- 邮件整体左对齐；不使用居中容器。
- 所有锚点使用带引号的 `href`，默认指向 `{{SIMULATION_URL}}`。

## 校验

需要 Python 3.10 或更高版本（仅使用标准库）。

```bash
python scripts/validate_sim_email.py generated_email.html
```

如使用公司自有、但不是 `.internal` 后缀的内网主机，显式添加白名单：

```bash
python scripts/validate_sim_email.py generated_email.html --allowed-host training.corp.example
```

运行单元测试：

```bash
python -m unittest discover -s tests -v
```

## 图标工具（可选）

仅在场景确实需要系统图标时使用：

```bash
python scripts/render_table_icon.py --preset shield
```

不应把图标添加到每封邮件中。
