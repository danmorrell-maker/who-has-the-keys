"""Render reports as plain text or JSON."""

from __future__ import annotations

import json
import textwrap

from .models import GrantReport

LABEL = {"high": "HIGH", "medium": "MEDIUM", "low": "LOW", "info": "OK / INFO", "unknown": "UNKNOWN"}


def _wrap(text: str, indent: str) -> str:
    return textwrap.fill(text, width=88, initial_indent=indent, subsequent_indent=indent)


def to_text(reports: list[GrantReport]) -> str:
    lines = ["Who Has the Keys: trust check", "=" * 29, ""]
    counts = {k: 0 for k in ("high", "medium", "low", "info")}
    for r in reports:
        counts[r.level] += 1
    lines.append(
        f"{len(reports)} apps, agents or keys found. "
        f"{counts['high']} need attention now, {counts['medium']} worth a look, "
        f"{counts['low'] + counts['info']} are low risk or fine."
    )
    start = [r for r in reports if r.level == "high"]
    if start:
        lines += ["", "Start here:"]
        for r in start:
            lines.append(f"  - {r.grant.app_name} ({r.grant.source})")
    for r in reports:
        g = r.grant
        lines += ["", "-" * 88, f"[{LABEL[r.level]}] {g.app_name}  ({g.source})"]
        if g.holders:
            lines.append(_wrap("Accounts: " + ", ".join(g.holders), "  "))
        if r.plain_scopes:
            lines.append("  What it can do:")
            for scope, level, meaning in r.plain_scopes:
                lines.append(_wrap(f"- {meaning}  [{LABEL[level]}]", "    "))
        for f in r.findings:
            lines.append(_wrap(f"* {f.title}: {f.detail}", "  "))
            if f.advice:
                lines.append(_wrap(f"What to do: {f.advice}", "    "))
    lines += [
        "",
        "-" * 88,
        "This tool only reads. It never changes or removes anything. To disconnect an app,",
        "use the admin page of the service it is connected to.",
    ]
    return "\n".join(lines) + "\n"


def to_json(reports: list[GrantReport]) -> str:
    out = []
    for r in reports:
        g = r.grant
        out.append({
            "app": g.app_name,
            "id": g.app_id,
            "source": g.source,
            "level": r.level,
            "holders": g.holders,
            "last_used": g.last_used.isoformat() if g.last_used else None,
            "scopes": [{"scope": s, "level": lv, "meaning": m} for s, lv, m in r.plain_scopes],
            "findings": [vars(f) for f in r.findings],
        })
    return json.dumps(out, indent=2) + "\n"
