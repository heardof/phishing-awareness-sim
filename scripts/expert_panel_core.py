"""Provider-independent contracts and deterministic scoring for the expert panel."""
from __future__ import annotations
from dataclasses import dataclass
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

def evaluate_reviews(reviews: list[dict[str, Any]]) -> dict[str, Any]:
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
