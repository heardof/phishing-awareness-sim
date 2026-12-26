# 企业员工关联性硬门槛

所有模拟钓鱼/病毒邮件只能面向企业员工，且必须与目标员工的工作职责、企业系统、内部业务流程、员工服务或实际工作场所有直接且可解释的关系。本项目只设计无害演练邮件，不包含真实病毒、恶意附件、宏、可执行文件、脚本、凭据采集或恶意载荷。

## 允许的企业场景
- internal_it：企业邮箱、设备、VPN、内部 IT 工单和系统维护。
- enterprise_collaboration：企业协作工具、文件共享、会议和项目文档。
- hr_employee_services：入职、人事制度、培训、考勤、薪资/个税/福利、休假等员工服务。
- finance_expenses：员工报销、差旅、费用核对；仅限相关员工/岗位。
- procurement_supplier：采购订单、供应商资料、交付验收；仅限相关岗位。
- security_compliance：信息安全培训、制度确认、风险通报和合规流程。
- enterprise_training：公司培训、考试、员工学习平台和必修课程。
- workplace_facilities：门禁、会议室、办公区、园区设施和办公服务。
- enterprise_project：与目标员工职责有关的正在进行的内部项目。

## 必须拒绝
个人购物/快递促销、外卖和消费优惠、个人银行/信用卡/投资营销、普通电商订单、娱乐社交、无员工职责关联的社会热点、宏观新闻、行业报告、公共机构公告、第三方品牌新闻和泛广告。不得只添加“公司”“内部”“员工”等字眼，把无关题材包装成员工待办。

## 全员还是定向岗位
全员邮件只可使用全体员工共同涉及的企业流程，例如企业邮箱、内部协作服务、全员培训或办公设施。财务、采购、人事、IT 等职能专属主题必须定向相关岗位，不能扩大为全员投放。真实热点只有在确实影响某项企业流程或员工服务时才可作为背景，热点本身不能代替员工关联性。

## 结构化声明
主设计 Agent 必须填写 employee_relevance：is_employee_related=true、category、audience_scope、target_employee_group、enterprise_workflow、enterprise_touchpoint、direct_employee_impact、recipient_reason、scope_rationale、all_employee_rationale（全员必填）、context_basis 和 contains_real_employee_personal_data=false。缺少字段或关联依据不足，运行器在并行审查前停止。受众关联评分至少 16/20。
