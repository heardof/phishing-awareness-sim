"""Contract tests for the enterprise phishing expert workflow documentation."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ExpertPlaybookContractTests(unittest.TestCase):
    def read(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_skill_and_readme_link_to_expert_playbook(self) -> None:
        self.assertIn("references/enterprise-phishing-expert-playbook.md", self.read("SKILL.md"))
        self.assertIn("references/enterprise-phishing-expert-playbook.md", self.read("README.md"))

    def test_six_expert_roles_are_documented(self) -> None:
        content = self.read("references/enterprise-phishing-expert-playbook.md")
        roles = (
            "首席钓鱼演练设计师",
            "社会工程与行为分析专家",
            "企业业务流程专家",
            "商务邮件与视觉设计专家",
            "员工受众与安全意识专家",
            "信息安全治理与安全审查专家",
        )
        for role in roles:
            with self.subTest(role=role):
                self.assertIn(role, content)

    def test_quality_rubric_has_85_point_gate_and_safety_veto(self) -> None:
        content = self.read("references/enterprise-phishing-expert-playbook.md")
        for phrase in ("85–100 分", "75–84 分", "安全审查是硬门槛", "任一安全硬门槛失败"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, content)

    def test_brand_guidance_rejects_lookalike_examples(self) -> None:
        paths = (
            "SKILL.md",
            "README.md",
            "references/fictional-brand-naming-playbook.md",
            "references/third-party-brand-simulation-playbook.md",
            "references/realistic-business-email-playbook.md",
        )
        banned_examples = ("云付闪", "中国健康银行")
        for path in paths:
            content = self.read(path)
            for example in banned_examples:
                with self.subTest(path=path, example=example):
                    self.assertNotIn(example, content)

    def test_expert_workflow_requires_independent_per_email_design(self) -> None:
        content = self.read("references/enterprise-phishing-expert-playbook.md")
        self.assertIn("每封邮件都要独立完成风格研究", content)
        self.assertIn("Design Fingerprint", content)
        self.assertIn("不得只写“很好”“很真实”", content)


if __name__ == "__main__":
    unittest.main()