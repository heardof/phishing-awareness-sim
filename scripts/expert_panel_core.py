"""Provider-independent contracts and deterministic scoring for the expert panel."""
from __future__ import annotations
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Any

@dataclass(frozen=True)
class RoleSpec:
    role_id: str
    display_name: str
    prompt_file: str
    score_limits: dict[str, int]
    security_gate: bool = False

ROLE_SPECS: tuple[RoleSpec, ...] = (
    RoleSpec("chief_designer", "首席钓鱼演练设计师", "chief_designer.md", {"scenario_completeness": 20}),
    RoleSpec("behavior_analyst", "社会工程与行为分析专家", "behavior_analyst.md", {"copy_quality": 15}),
    RoleSpec("business_process", "企业业务流程专家", "business_process.md", {"business_completeness": 15}),
    RoleSpec("visual_design", "商务邮件与视觉设计专家", "visual_design.md", {"visual_design": 15}),
    RoleSpec("audience_awareness", "员工受众与安全意识专家", "audience_awareness.md", {"audience_relevance": 20, "education_value": 15}),
    RoleSpec("security_governance", "信息安全治理与安全审查专家", "security_governance.md", {}, True),
)
SCORE_LIMITS = {key: limit for role in ROLE_SPECS for key, limit in role.score_limits.items()}



EMPLOYEE_RELEVANCE_CATEGORIES = {
    "internal_it", "enterprise_collaboration", "hr_employee_services",
    "finance_expenses", "procurement_supplier", "security_compliance",
    "enterprise_training", "workplace_facilities", "enterprise_project",
}


def validate_employee_relevance(assessment: Any) -> dict[str, Any]:
    """Require a direct, explicit connection to employees' enterprise work."""
    errors: list[str] = []
    if not isinstance(assessment, dict):
        return {"passed": False, "category": None,
                "errors": ["Missing structured employee_relevance assessment"]}
    if assessment.get("is_employee_related") is not True:
        errors.append("Scenario is not explicitly classified as employee-related")
    category = assessment.get("category")
    if category not in EMPLOYEE_RELEVANCE_CATEGORIES:
        errors.append("Scenario category is outside the approved enterprise employee scope")
    required = {
        "target_employee_group": "target employee group",
        "enterprise_workflow": "enterprise workflow",
        "enterprise_touchpoint": "company system, service or process",
        "direct_employee_impact": "direct impact on the employee",
        "recipient_reason": "why this employee receives the email",
        "scope_rationale": "reason the target scope is appropriate",
    }
    for key, label in required.items():
        value = assessment.get(key)
        if not isinstance(value, str) or len(value.strip()) < 8:
            errors.append(f"Missing or insufficient {label}")
    scope = assessment.get("audience_scope")
    if scope not in {"all_employees", "role_specific"}:
        errors.append("audience_scope must be all_employees or role_specific")
    if scope == "all_employees":
        rationale = assessment.get("all_employee_rationale")
        if not isinstance(rationale, str) or len(rationale.strip()) < 12:
            errors.append("Company-wide scenarios require a concrete all_employee_rationale")
    if assessment.get("context_basis") not in {
        "organization_confirmed_context", "synthetic_common_enterprise_workflow"
    }:
        errors.append("context_basis must distinguish confirmed context from a synthetic enterprise workflow")
    if assessment.get("contains_real_employee_personal_data") is not False:
        errors.append("contains_real_employee_personal_data must explicitly be false")
    return {
        "passed": not errors, "category": category, "audience_scope": scope,
        "target_employee_group": assessment.get("target_employee_group"),
        "context_basis": assessment.get("context_basis"), "errors": errors,
    }


class _VisibleEmailText(HTMLParser):
    """Extract visible copy while excluding document metadata and CSS."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignored: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"head", "style", "script", "title"}:
            self.ignored.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"head", "style", "script", "title"} and tag in self.ignored:
            self.ignored.reverse()
            self.ignored.remove(tag)
            self.ignored.reverse()

    def handle_data(self, data: str) -> None:
        if not self.ignored:
            self.parts.append(data)


def assess_email_concision(html: str) -> dict[str, Any]:
    """Prefer short business emails; flag copy that fills a page."""
    parser = _VisibleEmailText()
    parser.feed(html or "")
    visible = " ".join(" ".join(parser.parts).split())
    cjk = sum(
        0x3400 <= ord(char) <= 0x4DBF or 0x4E00 <= ord(char) <= 0x9FFF
        or 0xF900 <= ord(char) <= 0xFAFF
        for char in visible
    )
    if cjk >= 20:
        metric, count, preferred, maximum, unit = "cjk_characters", cjk, 180, 300, "汉字"
    else:
        metric, count, preferred, maximum, unit = "words", len(visible.split()), 120, 180, "words"
    status = "TOO_LONG" if count > maximum else (
        "TRIM_RECOMMENDED" if count > preferred else "COMPACT"
    )
    return {
        "status": status, "metric": metric, "visible_count": count,
        "unit": unit, "preferred_maximum": preferred, "hard_maximum": maximum,
    }


def evaluate_reviews(reviews: list[dict[str, Any]], employee_relevance: Any = None) -> dict[str, Any]:
    """Fail closed on incomplete panel reviews, hard stops or invalid scoring."""
    by_role: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    for item in reviews:
        role_id = item.get("role_id")
        if role_id not in {role.role_id for role in ROLE_SPECS}:
            errors.append(f"Unknown reviewer role: {role_id!r}")
            continue
        if role_id in by_role:
            errors.append(f"Duplicate review from role: {role_id}")
            continue
        by_role[role_id] = item
    expected = {role.role_id for role in ROLE_SPECS}
    missing = sorted(expected - set(by_role))
    if missing:
        errors.append("Missing independent reviews: " + ", ".join(missing))

    dimensions: dict[str, int] = {}
    findings: list[dict[str, Any]] = []
    hard_stops: list[str] = []
    employee_gate = validate_employee_relevance(employee_relevance)
    if not employee_gate['passed']:
        hard_stops.extend('Employee relevance gate: ' + item for item in employee_gate['errors'])
    for role in ROLE_SPECS:
        review = by_role.get(role.role_id)
        if review is None:
            continue
        scores = review.get("dimension_scores") or {}
        expected_dimensions = set(role.score_limits)
        if set(scores) != expected_dimensions:
            errors.append(
                f"{role.role_id} must score exactly {sorted(expected_dimensions)}; "
                f"received {sorted(scores)}"
            )
        for name, maximum in role.score_limits.items():
            value = scores.get(name)
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
                errors.append(f"Invalid score for {role.role_id}.{name}; expected integer 0..{maximum}")
            else:
                dimensions[name] = value
        items = review.get("findings") or []
        if not isinstance(items, list):
            errors.append(f"{role.role_id}.findings must be a list")
            items = []
        for finding in items:
            if not isinstance(finding, dict):
                errors.append(f"Malformed finding from {role.role_id}")
                continue
            finding = dict(finding)
            finding["reviewer"] = role.role_id
            findings.append(finding)
            if finding.get("severity") == "critical":
                hard_stops.append(
                    f"Critical finding from {role.role_id}: {finding.get('title', 'untitled')}"
                )
        if review.get("hard_stop") is True:
            hard_stops.append(
                review.get("hard_stop_reason") or f"{role.role_id} raised a hard stop"
            )
        if role.security_gate:
            if review.get("security_clear") is not True:
                hard_stops.append("Security governance reviewer did not explicitly clear the design")
            if not review.get("summary"):
                errors.append("Security reviewer must provide a written summary")

    total = sum(dimensions.values()) if len(dimensions) == len(SCORE_LIMITS) else None
    floors = {name: (maximum * 3 + 4) // 5 for name, maximum in SCORE_LIMITS.items()}
    floors["audience_relevance"] = 16
    weak = [name for name, floor in floors.items() if name in dimensions and dimensions[name] < floor]
    if errors or hard_stops:
        status = "BLOCKED"
    elif total is not None and total >= 85 and not weak and not any(
        finding.get("severity") == "high" for finding in findings
    ):
        status = "REVIEW_READY_FOR_PREPARATION"
    else:
        status = "REVISION_REQUIRED"
    return {
        "status": status,
        "employee_relevance_gate": employee_gate,
        "total_score": total,
        "dimension_scores": dimensions,
        "dimension_maxima": SCORE_LIMITS,
        "dimension_thresholds": floors,
        "weak_dimensions": weak,
        "findings": findings,
        "hard_stop_reasons": hard_stops,
        "contract_errors": errors,
        "reviewed_roles": sorted(by_role),
        "missing_roles": missing,
    }
