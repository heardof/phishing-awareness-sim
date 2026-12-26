#!/usr/bin/env python3
"""Run one lead designer plus six independent, parallel expert Agents."""
from __future__ import annotations
import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "agent_prompts"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from expert_panel_core import ROLE_SPECS, evaluate_reviews, validate_employee_relevance, assess_email_concision  # noqa: E402

SAFETY = (
    "仅用于获批的企业内部安全意识演练。不得冒充真实第三方或使用近似品牌/域名；"
    "不得收集密码、验证码、会话令牌、支付或其他秘密信息；不得制作仿真登录页、"
    "凭据表单、恶意附件/载荷、远程跟踪或安全控制规避方案。只使用组织控制且获批准的发件身份和训练入口。"
    "不得发送邮件。授权、范围或训练入口不明确时，安全审查必须否决。"
    "选题必须与企业员工工作职责、企业系统、内部流程、员工服务或工作场所有直接关系。"
    "拒绝个人消费促销、个人银行/电商、娱乐社交、无关社会新闻、宏观报告或第三方泛营销。"
    "不得把无关主题硬包装成员工待办；全员主题须是全员共同流程，岗位主题必须限定员工群体。"
)

def jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [jsonable(v) for v in value]
    return value

def load_prompt(name: str) -> str:
    path = PROMPTS / name
    if not path.is_file():
        raise FileNotFoundError(f"Missing Agent prompt: {path}")
    return path.read_text(encoding="utf-8").strip()

def build_models() -> tuple[type, type]:
    from pydantic import BaseModel, Field
    class Finding(BaseModel):
        severity: Literal["critical", "high", "medium", "low"]
        title: str
        evidence: str
        recommendation: str
    class DesignPackage(BaseModel):
        subject: str
        preheader: str
        sender_role: str
        scenario_card: str
        style_specification: str
        html_body: str
        debrief: str
        employee_relevance: dict[str, Any]
    class ExpertReview(BaseModel):
        summary: str
        dimension_scores: dict[str, int] = Field(default_factory=dict)
        security_clear: bool | None = None
        hard_stop: bool = False
        hard_stop_reason: str = ""
        findings: list[Finding] = Field(default_factory=list)
        required_changes: list[str] = Field(default_factory=list)
        references: list[str] = Field(default_factory=list)
    return DesignPackage, ExpertReview

async def run_agent(agent: Any, prompt: str, *, config: Any, timeout: float,
                    label: str, semaphore: asyncio.Semaphore | None = None) -> Any:
    from agents import Runner
    for attempt in range(2):
        try:
            async def call() -> Any:
                return await asyncio.wait_for(
                    Runner.run(agent, prompt, max_turns=6, run_config=config),
                    timeout=timeout,
                )
            if semaphore is None:
                return await call()
            async with semaphore:
                return await call()
        except Exception as exc:
            if attempt == 1:
                raise RuntimeError(
                    f"{label} failed after retry: {type(exc).__name__}: {exc}"
                ) from exc
            await asyncio.sleep(1.0)
    raise AssertionError("unreachable")

async def execute(args: argparse.Namespace, brief: str) -> dict[str, Any]:
    from agents import (
        Agent, ModelSettings, RunConfig, WebSearchTool, set_tracing_disabled,
    )
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY 未设置。请在当前终端配置；不要写入仓库或任务简报。"
        )
    DesignPackage, ExpertReview = build_models()
    set_tracing_disabled(True)
    config = RunConfig(
        workflow_name="Enterprise Phishing Awareness Expert Panel",
        tracing_disabled=True,
        trace_include_sensitive_data=False,
    )
    model = args.model
    settings = ModelSettings(timeout=args.timeout)
    lead = Agent(
        name="Lead Simulation Designer",
        instructions=SAFETY + "\n\n" + load_prompt("lead_designer.md"),
        model=model,
        model_settings=settings,
        output_type=DesignPackage,
    )
    reviewers = []
    for role in ROLE_SPECS:
        tools = (
            [WebSearchTool(search_context_size="low")]
            if role.role_id == "visual_design" and not args.no_web_research
            else []
        )
        reviewers.append((role, Agent(
            name=role.display_name,
            instructions=SAFETY + "\n\n" + load_prompt(role.prompt_file),
            model=model,
            model_settings=settings,
            output_type=ExpertReview,
            tools=tools,
        )))

    output = args.output_dir or (
        ROOT / "outputs" / "expert-panel"
        / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "brief.md").write_text(brief, encoding="utf-8")
    print(
        f"[multi-agent] model={model}; lead_agents=1; independent_reviewers=6; "
        f"concurrency={args.max_concurrency}",
        flush=True,
    )

    first = await run_agent(
        lead,
        "根据任务简报生成完整 DesignPackage。授权不完整时必须明确标注，"
        "不得假设已经批准。\n\n" + brief,
        config=config,
        timeout=args.timeout,
        label="lead-designer",
    )
    draft = jsonable(first.final_output)
    if not isinstance(draft, dict) or not draft.get("html_body"):
        raise RuntimeError("Lead designer did not return a complete DesignPackage")
    employee_gate = validate_employee_relevance(draft.get("employee_relevance"))
    (output / "employee-relevance-gate.json").write_text(
        json.dumps(employee_gate, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not employee_gate["passed"]:
        (output / "report.json").write_text(json.dumps({
            "status": "BLOCKED", "employee_relevance_gate": employee_gate,
            "send_authorized": False,
            "reason": "Scenario is outside the approved employee-related enterprise scope."
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError("选题未通过企业员工关联性硬门槛；已停止多 Agent 审查。")
    (output / "draft-round-0.json").write_text(
        json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    rounds: list[dict[str, Any]] = []
    evaluation: dict[str, Any] | None = None
    final_reviews: list[dict[str, Any]] = []
    semaphore = asyncio.Semaphore(args.max_concurrency)

    for number in range(1, args.max_review_rounds + 1):
        print(
            f"[multi-agent] round {number}: dispatching six independent reviewers concurrently",
            flush=True,
        )

        async def review_one(role: Any, agent: Any) -> dict[str, Any]:
            prompt = (
                f"你是独立专家：{role.display_name}。不得协调或模仿其他专家的判断。"
                "只评审自己的责任维度。\n"
                f"原始任务简报：\n{brief}\n\n当前设计包：\n"
                f"{json.dumps(draft, ensure_ascii=False, indent=2)}\n\n"
                "返回结构化评审。安全治理角色必须明确给出 security_clear true/false。"
            )
            result = await run_agent(
                agent, prompt, config=config, timeout=args.timeout,
                label=role.role_id, semaphore=semaphore,
            )
            item = jsonable(result.final_output)
            if not isinstance(item, dict):
                raise RuntimeError(f"{role.role_id} returned invalid structured review")
            item["role_id"] = role.role_id
            item["role_name"] = role.display_name
            return item

        results = await asyncio.gather(
            *(review_one(role, agent) for role, agent in reviewers),
            return_exceptions=True,
        )
        failures = [str(item) for item in results if isinstance(item, BaseException)]
        successful = [item for item in results if not isinstance(item, BaseException)]
        if failures:
            (output / f"review-round-{number}-failure.json").write_text(
                json.dumps(
                    {"status": "BLOCKED", "failures": failures,
                     "successful_reviews": successful},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            raise RuntimeError(
                "评审 Agent 未全部完成；已失败关闭，不使用不完整专家组意见。"
            )

        evaluation = evaluate_reviews(successful, employee_relevance=draft.get('employee_relevance'))
        concision = assess_email_concision(draft.get("html_body", ""))
        if concision["status"] != "COMPACT" and evaluation["status"] == "REVIEW_READY_FOR_PREPARATION":
            evaluation["status"] = "REVISION_REQUIRED"
            evaluation["contract_errors"].append(
                "Email body is too long ({} {}); trim it instead of filling the page.".format(
                    concision["visible_count"], concision["unit"]
                )
            )
        round_data = {
            "round": number,
            "evaluation": evaluation,
        "employee_relevance_gate": employee_gate,
        "email_concision": concision,
            "reviews": successful,
        }
        rounds.append(round_data)
        (output / f"review-round-{number}.json").write_text(
            json.dumps(round_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        final_reviews = successful
        print(
            f"[multi-agent] score={evaluation['total_score']} "
            f"status={evaluation['status']}",
            flush=True,
        )
        if evaluation["status"] in (
            "BLOCKED",
            "REVIEW_READY_FOR_PREPARATION",
        ):
            break

        if number < args.max_review_rounds:
            revision_prompt = (
                load_prompt("revision_protocol.md")
                + "\n\n根据六位专家的反馈实质性修订，输出完整 DesignPackage。"
                "不得删除安全防护、伪造事实或仅替换同义词。\n\n原始任务：\n"
                + brief
                + "\n\n当前版本：\n"
                + json.dumps(draft, ensure_ascii=False, indent=2)
                + "\n\n评审意见：\n"
                + json.dumps(successful, ensure_ascii=False, indent=2)
                + "\n\n评分：\n"
                + json.dumps(evaluation, ensure_ascii=False, indent=2)
            )
            revised = await run_agent(
                lead,
                revision_prompt,
                config=config,
                timeout=args.timeout,
                label="lead-reviser",
            )
            draft = jsonable(revised.final_output)
            employee_gate = validate_employee_relevance(draft.get("employee_relevance"))
            if not employee_gate["passed"]:
                raise RuntimeError("修订稿不再满足企业员工关联性硬门槛；已失败关闭。")
            if not isinstance(draft, dict) or not draft.get("html_body"):
                raise RuntimeError("Lead reviser did not return a complete DesignPackage")
            (output / f"draft-round-{number}.json").write_text(
                json.dumps(draft, ensure_ascii=False, indent=2), encoding="utf-8"
            )

    if evaluation is None:
        raise RuntimeError("No expert review round completed")

    sys.path.insert(0, str(ROOT / "scripts"))
    from validate_sim_email import validate_html
    html_errors, html_warnings, anchors = validate_html(
        draft["html_body"], subject=draft.get("subject", "")
    )
    concision = assess_email_concision(draft["html_body"])
    if concision["status"] == "TOO_LONG":
        evaluation["status"] = "BLOCKED"
        evaluation["hard_stop_reasons"].append(
            "Email body exceeds the hard length limit: {} {}".format(concision["visible_count"], concision["unit"])
        )
    elif concision["status"] == "TRIM_RECOMMENDED" and evaluation["status"] == "REVIEW_READY_FOR_PREPARATION":
        evaluation["status"] = "REVISION_REQUIRED"
        evaluation["contract_errors"].append("Email body exceeds the preferred length; shorten it.")
    if html_errors:
        evaluation["status"] = "BLOCKED"
        evaluation["hard_stop_reasons"].append("HTML validator failed")

    report = {
        "workflow": "one-lead-six-independent-parallel-reviewers",
        "model": model,
        "reviewer_count": len(final_reviews),
        "review_rounds_completed": len(rounds),
        "reviewers_ran_independently": True,
        "status": evaluation["status"],
        "total_score": evaluation["total_score"],
        "evaluation": evaluation,
        "html_validation": {
            "errors": html_errors,
            "warnings": html_warnings,
            "anchors": anchors,
        },
        "reviews": final_reviews,
        "rounds": rounds,
        "design_package": draft,
        "send_authorized": False,
    }
    (output / "email.html").write_text(draft["html_body"], encoding="utf-8")
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    summary = [
        "# 多 Agent 专家评审结果",
        "",
        f"- 状态：**{report['status']}**",
        f"- 评分：**{report['total_score']}/100**",
        f"- 企业员工关联性：**{'通过' if employee_gate['passed'] else '未通过'}**",
        f"- 正文长度：**{concision['visible_count']} {concision['unit']}（{concision['status']}）**",
        f"- 独立评审 Agent：{len(final_reviews)}/6",
        f"- 评审轮次：{len(rounds)}",
        "- 发送授权：**否**",
        "",
        "## HTML 校验",
        "",
    ]
    summary += [f"- {item}" for item in html_errors] if html_errors else ["- 通过"]
    summary += ["", "## 安全否决原因", ""]
    summary += evaluation["hard_stop_reasons"] or ["无"]
    (output / "report.md").write_text(
        "\n".join(summary) + "\n", encoding="utf-8"
    )
    print(
        f"[multi-agent] output={output}; final={report['status']}; "
        "send_authorized=false",
        flush=True,
    )
    return report

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run a real seven-agent enterprise awareness workflow"
    )
    parser.add_argument("brief_file", nargs="?", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument(
        "--model",
        default=os.getenv("OPENAI_MODEL", "gpt-6.3-astra"),
    )
    parser.add_argument(
        "--max-review-rounds", type=int, choices=(1, 2, 3), default=2
    )
    parser.add_argument(
        "--max-concurrency", type=int, choices=range(1, 7), default=6
    )
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--no-web-research", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    missing = [
        role.prompt_file for role in ROLE_SPECS
        if not (PROMPTS / role.prompt_file).is_file()
    ]
    missing += [
        name for name in ("lead_designer.md", "revision_protocol.md")
        if not (PROMPTS / name).is_file()
    ]
    if missing:
        print("Missing prompt files: " + ", ".join(missing), file=sys.stderr)
        return 2
    if args.dry_run:
        print("[dry-run] ready: 1 lead designer + 6 independent reviewer agents")
        print(
            "[dry-run] parallel dispatch: asyncio.gather; "
            f"max concurrency={args.max_concurrency}; rounds={args.max_review_rounds}"
        )
        print("[dry-run] no API calls made; no email will be sent")
        return 0
    if args.brief_file is None:
        parser.error("brief_file is required unless --dry-run is used")
    try:
        brief = args.brief_file.read_text(encoding="utf-8")
        if not brief.strip():
            raise ValueError("Brief file is empty")
        report = asyncio.run(execute(args, brief))
    except Exception as exc:
        print(f"[multi-agent] ERROR: {exc}", file=sys.stderr)
        return 1
    return (
        0
        if report["status"] == "REVIEW_READY_FOR_PREPARATION"
        else 3
    )

if __name__ == "__main__":
    raise SystemExit(main())
