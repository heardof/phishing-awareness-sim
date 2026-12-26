# phishing-awareness-sim

面向企业内部、已获正式授权的全员安全意识演练邮件生成技能。默认受众为全体公司员工，邮件正文按发件来源设计，整体左对齐。

## 核心规则

- 默认面向全体员工，不按部门拆分；主题使用全员都能理解的办公场景。
- 区分内部系统通知、内部同事邮件、外部业务来信模拟和外部系统通知。
- 不强制使用同一套 Logo、图标、品牌条、状态标签、卡片或居中按钮。
- HTML 全程左对齐。
- 链接固定使用用户指定的写法：`<a href="link">链接文字</a>`。
- **必须原样保留 `href="link"`；不得替换成 URL、域名、变量或其他占位符。**
- 不收集真实账号、密码、验证码或其他敏感信息。
- 外部来信模拟不得冒充真实第三方品牌/人员，必须保留邮件网关外部发件提醒。

## 校验

需要 Python 3.10 或更高版本（仅使用标准库）。

```bash
python scripts/validate_sim_email.py generated_email.html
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
