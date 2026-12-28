"""Deterministic tests for the real multi-agent runtime contract."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from expert_panel_core import ROLE_SPECS, evaluate_reviews, validate_employee_relevance, assess_email_concision  # noqa: E402

def valid_employee_relevance(**overrides):
    data = {
        "is_employee_related": True,
        "category": "internal_it",
        "audience_scope": "all_employees",
        "target_employee_group": "全体在职员工",
        "enterprise_workflow": "企业邮箱服务状态维护与员工日常办公访问",
        "enterprise_touchpoint": "公司统一邮箱与内部 IT 服务台",
        "direct_employee_impact": "可能影响员工日常收发工作邮件及协作安排",
        "recipient_reason": "目标员工均使用企业邮箱开展日常工作",
        "scope_rationale": "该服务由公司统一提供且覆盖所有在职员工",
        "all_employee_rationale": "企业邮箱为全体员工共同使用的基础办公服务",
        "context_basis": "synthetic_common_enterprise_workflow",
        "contains_real_employee_personal_data": False,
    }
    data.update(overrides)
    return data

def full_reviews(*, security_clear=True, hard_stop=False, scenario_score=20, audience_score=20, include_critical=False):
    scores = {
        "chief_designer": {"scenario_completeness": scenario_score},
        "behavior_analyst": {"copy_quality": 15},
        "business_process": {"business_completeness": 15},
        "visual_design": {"visual_design": 15},
        "audience_awareness": {"audience_relevance": audience_score, "education_value": 15},
        "security_governance": {},
    }
    return [{
        "role_id": role.role_id,
        "dimension_scores": scores[role.role_id],
        "summary": "independent review evidence",
        "security_clear": security_clear if role.security_gate else None,
        "hard_stop": hard_stop if role.security_gate else False,
        "hard_stop_reason": "missing authorization" if hard_stop else "",
        "findings": (
            [{"severity": "critical", "title": "unsafe identity", "evidence": "test", "recommendation": "replace"}]
            if include_critical and role.role_id == "business_process" else []
        ),
    } for role in ROLE_SPECS]

class MultiAgentRuntimeContractTests(unittest.TestCase):
    def test_skill_is_platform_agnostic_and_api_key_is_optional(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        guide = (ROOT / "references" / "multi-agent-runtime.md").read_text(encoding="utf-8")
        self.assertIn("平台无关的执行方式", skill)
        self.assertIn("不得把 OpenAI", skill)
        self.assertIn("用户在 AI 对话中要求使用本 Skill 时", skill)
        self.assertIn("单模型多视角评审，非独立 Agent", skill)
        self.assertIn("不是 Skill 的使用前置条件", readme)
        self.assertIn("Skill 对话内使用不需要 API Key", guide)
        self.assertIn("仅适用于主动选择", guide)
        self.assertNotIn("必须真实调用独立 Agent：执行 python scripts/run_expert_panel.py", skill)

    def test_six_reviewers_are_independent_roles_with_all_100_points_assigned(self):
        self.assertEqual(len(ROLE_SPECS), 6)
        self.assertEqual(sum(sum(r.score_limits.values()) for r in ROLE_SPECS), 100)
        self.assertEqual(len({r.role_id for r in ROLE_SPECS}), 6)

    def test_complete_panel_with_safety_clearance_passes(self):
        result = evaluate_reviews(full_reviews(), employee_relevance=valid_employee_relevance())
        self.assertEqual(result["status"], "REVIEW_READY_FOR_PREPARATION")
        self.assertEqual(result["total_score"], 100)
        self.assertEqual(result["missing_roles"], [])

    def test_security_veto_overrides_perfect_quality_score(self):
        result = evaluate_reviews(full_reviews(security_clear=False, hard_stop=True), employee_relevance=valid_employee_relevance())
        self.assertEqual(result["total_score"], 100)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(result["hard_stop_reasons"])

    def test_critical_finding_blocks_even_when_security_agent_clears(self):
        self.assertEqual(evaluate_reviews(full_reviews(include_critical=True), employee_relevance=valid_employee_relevance())["status"], "BLOCKED")

    def test_missing_agent_result_fails_closed(self):
        result = evaluate_reviews(full_reviews()[:-1], employee_relevance=valid_employee_relevance())
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("security_governance", result["missing_roles"])

    def test_below_threshold_score_requires_revision(self):
        result = evaluate_reviews(full_reviews(scenario_score=15), employee_relevance=valid_employee_relevance())
        self.assertEqual(result["total_score"], 95)
        self.assertEqual(result["status"], "REVIEW_READY_FOR_PREPARATION")
        result = evaluate_reviews(full_reviews(scenario_score=11), employee_relevance=valid_employee_relevance())
        self.assertEqual(result["status"], "REVISION_REQUIRED")
        self.assertIn("scenario_completeness", result["weak_dimensions"])

    def test_runtime_dry_run_needs_no_api_key_or_network(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "run_expert_panel.py"), "--dry-run"],
            cwd=ROOT, capture_output=True, text=True, timeout=20
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("6 independent reviewer agents", result.stdout)
        self.assertIn("no API calls made", result.stdout)

    def test_runtime_uses_parallel_agent_dispatch(self):
        source = (ROOT / "scripts" / "run_expert_panel.py").read_text(encoding="utf-8")
        self.assertIn("asyncio.gather(", source)
        self.assertIn("dispatching six independent reviewers concurrently", source)
        self.assertIn("set_tracing_disabled(True)", source)




    def test_missing_employee_relevance_assessment_blocks(self):
        result = evaluate_reviews(full_reviews(), employee_relevance=None)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["employee_relevance_gate"]["passed"])

    def test_unrelated_consumer_topic_is_rejected(self):
        result = validate_employee_relevance(
            valid_employee_relevance(category="consumer_promotion")
        )
        self.assertFalse(result["passed"])

    def test_false_employee_related_claim_is_rejected(self):
        result = validate_employee_relevance(
            valid_employee_relevance(is_employee_related=False)
        )
        self.assertFalse(result["passed"])

    def test_all_employee_scope_requires_shared_workflow_rationale(self):
        result = validate_employee_relevance(
            valid_employee_relevance(all_employee_rationale="")
        )
        self.assertFalse(result["passed"])

    def test_role_specific_enterprise_topic_can_pass(self):
        result = validate_employee_relevance(valid_employee_relevance(
            category="finance_expenses",
            audience_scope="role_specific",
            target_employee_group="负责员工报销审核的财务团队",
            enterprise_workflow="员工差旅报销审核与费用单据流转",
            enterprise_touchpoint="企业报销系统",
            direct_employee_impact="财务人员需核对报销单据的业务字段",
            recipient_reason="收件人承担企业差旅报销审核职责",
            scope_rationale="仅财务报销审核岗位执行该流程",
            all_employee_rationale="",
        ))
        self.assertTrue(result["passed"])

    def test_audience_relevance_floor_is_16(self):
        result = evaluate_reviews(
            full_reviews(), employee_relevance=valid_employee_relevance()
        )
        self.assertEqual(result["dimension_thresholds"]["audience_relevance"], 16)

    def test_email_concision_extracts_visible_text_and_flags_long_copy(self):
        short = '<html><head><title>Hidden subject</title></head><body><p>员工邮箱服务维护通知，请按需安排工作。</p></body></html>'
        long = '<html><body><p>' + ('员工请及时查看企业系统维护相关安排并确认后续工作流程。' * 40) + '</p></body></html>'
        self.assertEqual(assess_email_concision(short)["status"], "COMPACT")
        self.assertEqual(assess_email_concision(long)["status"], "TOO_LONG")


    def test_audience_relevance_below_16_requires_revision(self):
        result = evaluate_reviews(
            full_reviews(audience_score=15),
            employee_relevance=valid_employee_relevance(),
        )
        self.assertEqual(result["status"], "REVISION_REQUIRED")
        self.assertIn("audience_relevance", result["weak_dimensions"])


if __name__ == "__main__":
    unittest.main()
