# phishing-awareness-sim

面向企业内部、已获正式授权的全员安全意识演练邮件生成技能。默认受众为全体公司员工，邮件正文按发件来源设计，整体左对齐。

## 核心规则

- 默认面向全体员工，不按部门拆分；主题使用全员都能理解的办公场景。
- 区分内部系统通知、内部同事邮件、外部业务来信模拟和外部系统通知。
- 不强制使用同一套 Logo、图标、品牌条、状态标签、卡片或居中按钮。
- HTML 全程左对齐。
- 正式邮件必须使用公司控制、员工可访问的真实内网 URL；禁止输出 `{{...}}`、模板变量或占位符。
- 所有锚点使用带双引号的 `href`。HTML 语法示例：`<a href="link">查看通知</a>`；投递时必须将 link 写成真实内网地址。
- 没有实际内网演练入口时，不得生成假链接；应先向用户索取公司实际地址。
- 不收集真实账号、密码、验证码或其他敏感信息。
- 外部来信模拟不得冒充真实第三方品牌/人员，必须保留邮件网关外部发件提醒。

## 校验

需要 Python 3.10 或更高版本（仅使用标准库）。

公司必须先提供自己的内网演练主机名，并显式加入允许列表：

```bash
python scripts/validate_sim_email.py generated_email.html --allowed-host training.company.internal
```

单元测试：

```bash
python -m unittest discover -s tests -v
```

## 图标工具（可选）

只有在场景确实需要系统图标时才使用：

```bash
python scripts/render_table_icon.py --preset shield
```
