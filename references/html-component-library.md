# HTML 邮件组件库（无外部资源）

本组件库提供可组合的邮件结构示例。所有组件均使用 HTML 和内联 CSS，不需要独立 CSS 文件、远程图片、SVG、Base64 或外部图标库。组件不是统一模板；每封邮件需根据场景独立选择、调整并组合。

## 1. 邮件基础骨架

建议采用 600–640px 的阅读宽度，外层使用 presentation table，内容由内层表格和语义化段落组成。关键样式必须直接写在元素的 `style` 属性中。

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style type="text/css">
    @media screen and (max-width:600px) {
      .mail-container { width:100% !important; }
      .mobile-stack { display:block !important; width:100% !important; }
    }
  </style>
</head>
<body style="margin:0;padding:0;background-color:#f3f5f7;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
    <tr>
      <td align="left" style="padding:18px 10px;">
        <table class="mail-container" role="presentation" width="640"
               cellpadding="0" cellspacing="0" border="0"
               style="width:640px;max-width:100%;background-color:#ffffff;">
          <tr>
            <td align="left" style="padding:24px;font-family:Arial,'Microsoft YaHei',sans-serif;
                                   font-size:14px;line-height:1.7;color:#333333;">
              <!-- 本封邮件独立设计的正文组件 -->
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
```

注意：
- 外层的布局表格加 `role="presentation"`。
- 真正表示业务数据的表格使用 `<th>` 标识列标题，不要标记为 presentation table。
- 不依赖媒体查询才能显示的样式；媒体查询仅做移动端增强。
- 在不能使用 `<style>` 的客户端中，内联样式仍须保持可读。

## 1.1 品牌栏和状态组件（按需使用）

品牌栏、服务名称、导航和状态标签可以由 HTML 表格及文字实现，不要求图片。它们是可选元素，不是固定模板。

### 品牌/服务名称栏

```html
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td align="left" style="padding:12px 16px;border-bottom:1px solid #e2e6ea;">
      <strong style="font-size:15px;color:#263746;">[经批准的品牌/服务名称]</strong>
      <span style="font-size:12px;color:#6b7280;">[产品或服务说明]</span>
    </td>
  </tr>
</table>
```

### 状态标签

```html
<table role="presentation" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td bgcolor="#fff4df" style="padding:4px 9px;background-color:#fff4df;color:#8a5a12;font-size:12px;font-weight:bold;">
      待完成
    </td>
  </tr>
</table>
```

状态可替换为“处理中”“已完成”“待确认”“即将到期”等，但只能使用与当前业务场景相符的状态；没有明确状态时不显示。颜色不是唯一表达方式，必须保留文字。不要把该组件复制到每封邮件。

## 2. 标题与分区

### 蓝色竖线分区标题

```html
<table role="presentation" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td width="4" bgcolor="#1686c9"
        style="width:4px;background-color:#1686c9;font-size:0;line-height:0;">&nbsp;</td>
    <td style="padding:2px 0 2px 10px;font-size:15px;line-height:1.5;
               color:#263746;font-weight:bold;">
      调整内容
    </td>
  </tr>
</table>
```

### 细分隔线

```html
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
  <tr><td height="1" bgcolor="#dfe4e8"
          style="height:1px;font-size:0;line-height:0;">&nbsp;</td></tr>
</table>
```

## 3. 业务信息表格

### 两列事项表

适合“字段 / 说明”，用于服务通知和政策说明。

```html
<table width="100%" cellpadding="0" cellspacing="0" border="0"
       style="width:100%;border-collapse:collapse;font-size:13px;line-height:1.6;color:#333333;">
  <tr>
    <th align="left" scope="col" width="28%"
        style="padding:9px 10px;border:1px solid #d8e0e8;background-color:#edf2f6;">
      调整项目
    </th>
    <th align="left" scope="col"
        style="padding:9px 10px;border:1px solid #d8e0e8;background-color:#edf2f6;">
      具体说明
    </th>
  </tr>
  <tr>
    <td style="padding:9px 10px;border:1px solid #d8e0e8;">自动归档</td>
    <td style="padding:9px 10px;border:1px solid #d8e0e8;">按邮件保留期限进入历史归档。</td>
  </tr>
  <tr>
    <td bgcolor="#f8fafb" style="padding:9px 10px;border:1px solid #d8e0e8;background-color:#f8fafb;">附件查看</td>
    <td bgcolor="#f8fafb" style="padding:9px 10px;border:1px solid #d8e0e8;background-color:#f8fafb;">历史归档中的大附件采用在线预览。</td>
  </tr>
</table>
```

### 三列前后对照表

适合规则、配置、流程变更。

```html
<table width="100%" cellpadding="0" cellspacing="0" border="0"
       style="width:100%;border-collapse:collapse;font-size:13px;line-height:1.6;">
  <tr>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">项目</th>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">调整前</th>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">调整后</th>
  </tr>
  <tr>
    <td style="padding:8px;border:1px solid #d8e0e8;">项目 A</td>
    <td style="padding:8px;border:1px solid #d8e0e8;">现有规则</td>
    <td style="padding:8px;border:1px solid #d8e0e8;">新规则</td>
  </tr>
</table>
```

仅在存在有来源支持的前后变化时使用，不得编造内容。

## 4. 说明区与重点信息

### 浅色说明区

```html
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td bgcolor="#f1f6fa"
        style="padding:13px 15px;background-color:#f1f6fa;
               border-left:3px solid #1686c9;color:#35495a;
               font-size:13px;line-height:1.7;">
      <strong>提前处理建议：</strong>
      请在规则生效前检查需要长期留存的资料。
    </td>
  </tr>
</table>
```

### 关键信息行

```html
<table role="presentation" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td style="padding:4px 18px 4px 0;color:#6b7280;font-size:13px;">生效时间</td>
    <td style="padding:4px 0;color:#263746;font-size:13px;font-weight:bold;">以已确认的日期为准</td>
  </tr>
  <tr>
    <td style="padding:4px 18px 4px 0;color:#6b7280;font-size:13px;">影响范围</td>
    <td style="padding:4px 0;color:#263746;font-size:13px;">按实际业务范围填写</td>
  </tr>
</table>
```

## 5. 时间轴与步骤

### 时间安排表

```html
<table width="100%" cellpadding="0" cellspacing="0" border="0"
       style="width:100%;border-collapse:collapse;font-size:13px;line-height:1.6;">
  <tr>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">时间</th>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">安排</th>
    <th align="left" scope="col" style="padding:8px;border:1px solid #d8e0e8;background-color:#edf2f6;">影响</th>
  </tr>
  <tr>
    <td style="padding:8px;border:1px solid #d8e0e8;">阶段一</td>
    <td style="padding:8px;border:1px solid #d8e0e8;">填写已确认的安排</td>
    <td style="padding:8px;border:1px solid #d8e0e8;">填写实际影响</td>
  </tr>
</table>
```

### 编号步骤

可使用真正的有序列表，也可以为旧邮件客户端采用表格编号。步骤内容必须描述合理、合规的员工动作；不要设计凭据收集、仿真登录或要求提供验证码的步骤。

## 6. HTML 原生图标

图标工具以 HTML 表格像素绘图，不生成图片、SVG、Base64 或外部资源。

```bash
python scripts/render_table_icon.py --preset doc
python scripts/render_table_icon.py --preset calendar
python scripts/render_table_icon.py --preset folder
python scripts/render_table_icon.py --preset user
python scripts/render_table_icon.py --preset shield
python scripts/render_table_icon.py --preset warning
```

可选预设：`doc`、`mail`、`calendar`、`folder`、`user`、`shield`、`lock`、`clock`、`info`、`warning`、`download`、`check`、`bell`。

自定义像素图使用 `.` 表示透明、`#` 主色、`+` 辅色、`*` 强调色：

```bash
python scripts/render_table_icon.py --grid "###/#+#/###" --cell-size 4 --primary "#176da5"
```

图标是装饰性内容，工具会给外层表格添加 `aria-hidden="true"`。有意义的状态或信息必须同时通过文本表达，不能只让读者看颜色或图形。

## 7. 轻量文字链接

```html
<a href="link" style="color:#0563c1;text-decoration:underline;font-weight:normal;">
  查看相关说明
</a>
```

链接文字要说明目的，不使用“点这里”等无信息标签。邮件可以没有链接，也可以包含多个链接；数量依据真实业务内容决定，不需要凑成一个固定数量。每一个 `<a>` 都必须逐字保留固定的 `href="link"`，不同链接可使用不同的说明文字。

## 8. 普通签名和自动发送说明

```html
<p style="margin:18px 0 0 0;font-size:14px;line-height:1.6;color:#333333;">
  IT 服务台
</p>
<p style="margin:3px 0 0 0;font-size:12px;line-height:1.6;color:#777777;">
  本邮件由内部系统自动发送，请勿直接回复。
</p>
```

仅在真实场景适合且有来源支持时使用；不可凭空编造部门和联系方式。

## 9. 组件选择规则

- 每封邮件独立调研，不复制完整组件组合。
- 复杂通知可以组合 3–5 种真正有信息价值的组件；简单往来不必强行装饰。
- 同一批邮件要变化的是内容结构和组件组合，不只是颜色。
- 重要内容始终以文本呈现；图标和颜色只是辅助。
- 保留左对齐。品牌/服务栏、Logo/文字标识、导航、状态标签/徽章都是可选组件；只在参考样式和业务状态适合时使用。正文不得重复 Subject。
