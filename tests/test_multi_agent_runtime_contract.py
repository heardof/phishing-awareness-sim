"""Deterministic tests for the real multi-agent runtime contract."""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from expert_panel_core import ROLE_SPECS, evaluate_reviews  # noqa: E402

def full_reviews(*, security_clear=True, hard_stop=False, scenario_score=20, include_critical=False):
    scores = {
        "chief_designer": {"scenario_completeness": scenario_score},
        "behavior_analyst": {"copy_quality": 15},
        "business_process": {"business_completeness": 15},
        "visual_design": {"visual_design": 15},
        "audience_awareness": {"audience_relevance": 20, "education_value": 15},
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
    def test_six_reviewers_are_independent_roles_with_all_100_points_assigned(self):
        self.assertEqual(len(ROLE_SPECS), 6)
        self.assertEqual(sum(sum(r.score_limits.values()) for r in ROLE_SPECS), 100)
        self.assertEqual(len({r.role_id for r in ROLE_SPECS}), 6)

    def test_complete_panel_with_safety_clearance_passes(self):
        result = evaluate_reviews(full_reviews())
        self.assertEqual(result["status"], "REVIEW_READY_FOR_PREPARATION")
        self.assertEqual(result["total_score"], 100)
        self.assertEqual(result["missing_roles"], [])

    def test_security_veto_overrides_perfect_quality_score(self):
        result = evaluate_reviews(full_reviews(security_clear=False, hard_stop=True))
        self.assertEqual(result["total_score"], 100)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertTrue(result["hard_stop_reasons"])

    def test_critical_finding_blocks_even_when_security_agent_clears(self):
        self.assertEqual(evaluate_reviews(full_reviews(include_critical=True))["status"], "BLOCKED")

    def test_missing_agent_result_fails_closed(self):
        result = evaluate_reviews(full_reviews()[:-1])
        self.assertEqual(result["status"], "BLOCKED")
        self.assertIn("security_governance", result["missing_roles"])

    def test_below_threshold_score_requires_revision(self):
        result = evaluate_reviews(full_reviews(scenario_score=15))
        self.assertEqual(result["total_score"], 95)
        self.assertEqual(result["status"], "REVIEW_READY_FOR_PREPARATION")
        result = evaluate_reviews(full_reviews(scenario_score=11))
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

if __name__ == "__main__":
    unittest.main()
