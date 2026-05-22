"""
maintenance_ai.py — Predictive Maintenance AI routes for MAHLE Checklist App
Uses Claude API to analyse NOT OK patterns from the last 30 days of submissions.
"""

import json
import logging
import os
from collections import defaultdict
from datetime import datetime, timedelta

import anthropic
from flask import Blueprint, jsonify, session

logger = logging.getLogger(__name__)

maintenance_bp = Blueprint("maintenance_ai", __name__)

# ── Claude client (reads ANTHROPIC_API_KEY from env) ──────────────────────────
_claude = None

def _get_claude():
    global _claude
    if _claude is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            return None  # Return None instead of raising error
        _claude = anthropic.Anthropic(api_key=api_key)
    return _claude


# ── Human-readable machine names ──────────────────────────────────────────────
MACHINE_NAMES = {
    "1_ep6_crimping_startup":       "EP6 Crimping Machine",
    "1b_clinching":                 "Altroz Clinching Machine",
    "2_dlt":                        "Altroz Leak Testing (DLT)",
    "3_module_assly":               "EP6 Module Assembly",
    "4_ep6_final_testing_startup":  "EP6 Final Testing",
    "5_fan_motor_assembly":         "EP6 Fan Motor Assembly",
    "6_balancing":                  "EP6 Balancing Machine",
    "7_fms":                        "EP6 FMS / Shroud Assembly",
    "8_ep6_firewall_startup":       "EP6 Firewall Machine",
    "fan_motor_assembly_balancing": "Fan Motor & Balancing (Setup)",
    "fms":                          "FMS (Setup)",
    "leak_testing":                 "Leak Testing (Setup)",
    "module_assembly_testing":      "Module Assembly & Testing (Setup)",
    "wheel_crimping":               "Wheel Crimping (Setup)",
}


# ── Data extraction helpers ────────────────────────────────────────────────────

def _collect_not_ok_patterns(days: int = 30) -> dict:
    """
    Query the last `days` days of submissions from the DB,
    parse each payload JSON, and return a nested dict:
      { slug: { question_label: [list of dates when NOT OK] } }
    """
    from models import Submission

    since = datetime.now() - timedelta(days=days)
    submissions = (
        Submission.query
        .filter(Submission.created_at >= since)
        .order_by(Submission.created_at.desc())
        .all()
    )

    # slug → label → list of date strings
    patterns: dict = defaultdict(lambda: defaultdict(list))

    for sub in submissions:
        if not sub.payload:
            continue
        try:
            payload = json.loads(sub.payload)
        except (json.JSONDecodeError, TypeError):
            continue

        date_str = sub.created_at.strftime("%Y-%m-%d") if sub.created_at else "unknown"

        for section in payload.get("sections", []):
            for item in section.get("items", []):
                val = str(item.get("value", "")).strip().upper()
                if val in ("NOT OK", "NOTOK", "NOT_OK", "NO", "FAIL", "FAILED"):
                    item_id = item.get("id", "")
                    raw_label = (
                        item.get("question")
                        or item.get("label")
                        or item.get("item")
                        or ""
                    )
                    # Resolve human-readable label from schema if not in payload
                    label = _get_question_label(sub.slug, item_id, raw_label)
                    if len(label) > 120:
                        label = label[:117] + "..."
                    patterns[sub.slug][label].append(date_str)

    return patterns


def _load_question_map(slug: str) -> dict:
    """
    Load the checklist schema for a slug and return a dict
    mapping item id → question text.
    """
    from pathlib import Path
    import json as _json

    # Try both checklist category folders
    base = Path(__file__).resolve().parent / "data" / "checklists"
    candidates = list(base.rglob(f"{slug}.json"))
    if not candidates:
        return {}
    try:
        schema = _json.loads(candidates[0].read_text(encoding="utf-8"))
        qmap = {}
        for section in schema.get("sections", []):
            for item in section.get("items", []):
                item_id = item.get("id")
                label = (
                    item.get("question")
                    or item.get("label")
                    or item.get("item")
                    or item_id
                    or "Unknown check"
                )
                if item_id:
                    qmap[item_id] = label[:120]
        return qmap
    except Exception:
        return {}


# Cache so we don't re-read files on every submission
_QMAP_CACHE: dict = {}


def _get_question_label(slug: str, item_id: str, fallback: str) -> str:
    if slug not in _QMAP_CACHE:
        _QMAP_CACHE[slug] = _load_question_map(slug)
    return _QMAP_CACHE[slug].get(item_id, fallback or item_id)


def _build_summary_text(patterns: dict, days: int) -> str:
    """Convert the patterns dict into a readable text block for Claude."""
    if not patterns:
        return "No NOT OK responses found in the last {} days.".format(days)

    lines = [f"NOT OK checklist responses — last {days} days:\n"]
    for slug, label_map in sorted(patterns.items()):
        machine = MACHINE_NAMES.get(slug, slug)
        lines.append(f"\nMachine: {machine} (slug: {slug})")
        for label, dates in sorted(label_map.items(), key=lambda x: -len(x[1])):
            count = len(dates)
            unique_days = len(set(dates))
            lines.append(
                f"  • [{count}x across {unique_days} day(s)] {label}"
            )
    return "\n".join(lines)
    """Convert the patterns dict into a readable text block for Claude."""
    if not patterns:
        return "No NOT OK responses found in the last {} days.".format(days)

    lines = [f"NOT OK checklist responses — last {days} days:\n"]
    for slug, label_map in sorted(patterns.items()):
        machine = MACHINE_NAMES.get(slug, slug)
        lines.append(f"\nMachine: {machine} (slug: {slug})")
        for label, dates in sorted(label_map.items(), key=lambda x: -len(x[1])):
            count = len(dates)
            unique_days = len(set(dates))
            lines.append(
                f"  • [{count}x across {unique_days} day(s)] {label}"
            )
    return "\n".join(lines)


# ── Claude call helpers ────────────────────────────────────────────────────────

_ALERT_SYSTEM_PROMPT = (
    "You are a predictive maintenance AI for a radiator assembly factory. "
    "Analyze the pattern of NOT OK checklist responses and identify which machines "
    "need maintenance soon. Be specific about which question/check keeps failing and "
    "suggest concrete action. "
    "Respond ONLY with valid JSON matching this exact schema — no markdown, no extra text:\n"
    '{"alerts":[{"machine":"<name>","slug":"<slug>","alert_level":"HIGH|MEDIUM|LOW",'
    '"pattern":"<what keeps failing and how often>","recommendation":"<action>"}],'
    '"summary":"<2-3 sentence overall plant health summary>"}'
)

_REPORT_SYSTEM_PROMPT = (
    "You are a predictive maintenance AI for a radiator assembly factory. "
    "Write a concise weekly maintenance report based on the NOT OK checklist patterns. "
    "Structure the report with: Executive Summary, Machine-by-Machine Analysis, "
    "Priority Actions, and Trend Observations. Use plain text with clear headings."
)


def _generate_rule_based_alerts(patterns: dict) -> dict:
    """
    Generate alerts using simple rule-based logic (FREE fallback mode).
    No API key required.
    """
    alerts = []
    for slug, label_map in patterns.items():
        machine = MACHINE_NAMES.get(slug, slug)
        for label, dates in label_map.items():
            count = len(dates)
            unique_days = len(set(dates))

            # Rule-based alert levels
            if unique_days >= 5 or count >= 10:
                alert_level = "HIGH"
                recommendation = f"Schedule immediate inspection and maintenance for {machine}. This issue has occurred {count} times across {unique_days} days."
            elif unique_days >= 3 or count >= 5:
                alert_level = "MEDIUM"
                recommendation = f"Plan maintenance for {machine} within the next week. This issue has occurred {count} times across {unique_days} days."
            elif unique_days >= 2 or count >= 3:
                alert_level = "LOW"
                recommendation = f"Monitor {machine} closely. This issue has occurred {count} times across {unique_days} days."
            else:
                continue  # Skip minor issues

            alerts.append({
                "machine": machine,
                "slug": slug,
                "alert_level": alert_level,
                "pattern": f"{label} - NOT OK {count} times across {unique_days} day(s)",
                "recommendation": recommendation
            })

    # Sort by alert level (HIGH first)
    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    alerts.sort(key=lambda x: level_order.get(x["alert_level"], 3))

    summary = f"Analysis based on rule-based logic (FREE mode). Found {len(alerts)} maintenance alerts. "
    if alerts:
        high_count = sum(1 for a in alerts if a["alert_level"] == "HIGH")
        if high_count > 0:
            summary += f"{high_count} high-priority issues require immediate attention."
        else:
            summary += "No critical issues detected, but some machines need monitoring."
    else:
        summary += "All machines operating within normal parameters."

    return {
        "alerts": alerts,
        "summary": summary,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "data_points": sum(len(dates) for label_map in patterns.values() for dates in label_map.values()),
        "mode": "rule_based_free"
    }


def _generate_rule_based_report(patterns: dict) -> str:
    """
    Generate weekly report using simple rule-based logic (FREE fallback mode).
    No API key required.
    """
    if not patterns:
        return """Weekly Maintenance Report
=========================

No NOT OK responses were recorded this week.
All machines appear to be operating within normal parameters.

Generated by rule-based analysis (FREE mode)."""

    lines = ["Weekly Maintenance Report", "=========================\n"]
    lines.append("Executive Summary\n----------------")
    lines.append(f"This report analyzes NOT OK patterns from the last 7 days using rule-based logic.\n")

    total_issues = sum(len(dates) for label_map in patterns.values() for dates in label_map.values())
    lines.append(f"Total NOT OK incidents: {total_issues}\n")

    lines.append("\nMachine-by-Machine Analysis\n--------------------------\n")

    for slug, label_map in sorted(patterns.items()):
        machine = MACHINE_NAMES.get(slug, slug)
        lines.append(f"\n{machine}")
        lines.append("-" * len(machine))

        for label, dates in sorted(label_map.items(), key=lambda x: -len(x[1])):
            count = len(dates)
            unique_days = len(set(dates))
            lines.append(f"  • {label}")
            lines.append(f"    Occurrences: {count} across {unique_days} day(s)")

            if unique_days >= 5 or count >= 10:
                lines.append(f"    Priority: HIGH - Immediate action required")
            elif unique_days >= 3 or count >= 5:
                lines.append(f"    Priority: MEDIUM - Schedule maintenance soon")
            else:
                lines.append(f"    Priority: LOW - Monitor closely")

    lines.append("\nPriority Actions\n---------------")
    lines.append("1. Address all HIGH priority issues immediately")
    lines.append("2. Schedule MEDIUM priority issues within the next week")
    lines.append("3. Continue monitoring LOW priority issues\n")

    lines.append("Trend Observations\n-----------------\n")
    lines.append("This report was generated using rule-based analysis (FREE mode).")
    lines.append("For AI-powered insights, configure ANTHROPIC_API_KEY environment variable.\n")

    return "\n".join(lines)


def _call_claude_alerts(summary_text: str) -> dict:
    client = _get_claude()
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        system=_ALERT_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    "Here is the NOT OK pattern data from our factory checklists:\n\n"
                    + summary_text
                    + "\n\nAnalyze and return the JSON alert structure."
                ),
            }
        ],
    )
    raw = message.content[0].text.strip()
    # Strip any accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw)


def _call_claude_report(summary_text: str) -> str:
    client = _get_claude()
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        system=_REPORT_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    "Here is the NOT OK pattern data from our factory checklists "
                    "for the past 7 days:\n\n"
                    + summary_text
                    + "\n\nWrite the weekly maintenance report."
                ),
            }
        ],
    )
    return message.content[0].text.strip()


# ── Flask routes ───────────────────────────────────────────────────────────────

@maintenance_bp.route("/api/ai/maintenance-alerts")
def maintenance_alerts():
    """
    GET /api/ai/maintenance-alerts
    Reads last 30 days of submissions, extracts NOT OK patterns,
    sends to Claude (if API key available), otherwise uses rule-based fallback.
    Returns structured JSON alert list.
    """
    if "user" not in session:
        return jsonify({"error": "Authentication required"}), 401
    role = session["user"].get("role")
    if role not in ("Admin", "Supervisor"):
        return jsonify({"error": "Access denied"}), 403

    try:
        patterns = _collect_not_ok_patterns(days=30)

        if not patterns:
            return jsonify({
                "alerts": [],
                "summary": "No NOT OK responses recorded in the last 30 days. Plant health looks good.",
                "data_points": 0,
                "mode": "no_data"
            })

        # Try Claude API first, fall back to rule-based if no API key
        client = _get_claude()
        if client:
            summary_text = _build_summary_text(patterns, days=30)
            result = _call_claude_alerts(summary_text)
            result["mode"] = "claude_ai"
        else:
            # Use free rule-based fallback
            result = _generate_rule_based_alerts(patterns)

        return jsonify(result)

    except Exception as e:
        logger.error(f"AI maintenance alerts error: {e}")
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500


@maintenance_bp.route("/api/ai/weekly-report")
def weekly_report():
    """
    GET /api/ai/weekly-report
    Reads last 7 days of submissions and asks Claude to write
    a formatted weekly maintenance report (if API key available),
    otherwise uses rule-based fallback.
    """
    if "user" not in session:
        return jsonify({"error": "Authentication required"}), 401
    role = session["user"].get("role")
    if role not in ("Admin", "Supervisor"):
        return jsonify({"error": "Access denied"}), 403

    try:
        patterns = _collect_not_ok_patterns(days=7)

        # Try Claude API first, fall back to rule-based if no API key
        client = _get_claude()
        if client:
            summary_text = _build_summary_text(patterns, days=7)
            if not patterns:
                report_text = (
                    "Weekly Maintenance Report\n"
                    "=========================\n\n"
                    "No NOT OK responses were recorded this week. "
                    "All machines appear to be operating within normal parameters."
                )
            else:
                report_text = _call_claude_report(summary_text)
            mode = "claude_ai"
        else:
            # Use free rule-based fallback
            report_text = _generate_rule_based_report(patterns)
            mode = "rule_based_free"

        return jsonify({
            "report": report_text,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "period": f"{(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')} to {datetime.now().strftime('%Y-%m-%d')}",
            "mode": mode
        })

    except Exception as e:
        logger.error(f"AI weekly report error: {e}")
        return jsonify({"error": f"Report generation failed: {str(e)}"}), 500
