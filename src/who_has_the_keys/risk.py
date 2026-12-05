"""Turn grants into plain-language findings."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional

from .models import Finding, Grant, GrantReport
from .scopes import explain

READS_MAIL = {
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.readonly",
}
SENDS_MAIL = {
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
}


def check(
    grant: Grant,
    now: Optional[datetime] = None,
    stale_days: int = 90,
    key_age_days: int = 365,
    shared_threshold: int = 3,
) -> GrantReport:
    now = now or datetime.now(timezone.utc)
    findings: list[Finding] = []
    plain = [(s, *explain(grant.source, s)) for s in grant.scopes]

    high = [p for p in plain if p[1] == "high"]
    if high:
        findings.append(Finding(
            "high",
            "Powerful access",
            "It can: " + "; ".join(p[2] for p in high) + ".",
            "Keep it only if you use it and trust who makes it. Ask whether a narrower option exists.",
        ))

    medium = [p for p in plain if p[1] == "medium"]
    if medium and not high:
        findings.append(Finding(
            "low",
            "Some sensitive access",
            "It can: " + "; ".join(p[2] for p in medium) + ".",
            "Fine for a tool you use and trust. Remove it when you stop using it.",
        ))

    if grant.unregistered:
        findings.append(Finding(
            "medium",
            "App not registered with Google",
            "Google lists this app as not registered, so it is harder to know who is behind it.",
            "Find out who makes it before keeping it connected.",
        ))

    unknown = [p[0] for p in plain if p[1] == "unknown"]
    if unknown:
        findings.append(Finding(
            "medium",
            "Access we can't explain yet",
            "Not in the library yet: " + ", ".join(unknown) + ".",
            "Look these up before trusting the app, then add them to the library for everyone.",
        ))

    if set(grant.scopes) & READS_MAIL and set(grant.scopes) & SENDS_MAIL:
        findings.append(Finding(
            "high",
            "Can both read and send your email",
            "Anything that reads incoming mail and can also send mail could be tricked by a "
            "message into sending email on your behalf. This matters most for AI agents.",
            "Give it read-only access unless sending is the whole point, and review what it sends.",
        ))

    if grant.last_used is not None:
        idle = (now - grant.last_used).days
        if idle >= stale_days:
            findings.append(Finding(
                "high" if high else "medium",
                "Not used in a long time",
                f"Last used {idle} days ago, but it still has access.",
                "If you no longer use it, disconnect it. You can reconnect later if needed.",
            ))
    else:
        findings.append(Finding(
            "info",
            "Last use unknown",
            "We can't see when this was last used.",
            "Ask yourself: do we still use this? If nobody knows, that is a good reason to remove it.",
        ))

    if grant.granted_at is not None and grant.source == "inventory":
        age = (now - grant.granted_at).days
        if age >= key_age_days:
            findings.append(Finding(
                "medium",
                "Old key",
                f"This key was created {age} days ago.",
                "Replace it with a fresh key and delete the old one.",
            ))

    if grant.source == "inventory" and not grant.holders:
        findings.append(Finding(
            "medium",
            "No owner",
            "Nobody is listed as responsible for this key.",
            "Name one person who knows why it exists and can turn it off.",
        ))

    if len(grant.holders) >= shared_threshold:
        findings.append(Finding(
            "medium",
            "Connected by many people",
            f"{len(grant.holders)} accounts have granted this app access.",
            "Decide as a team whether this app is approved, and remove it from accounts that don't need it.",
        ))

    if grant.notes:
        findings.append(Finding("info", "Note", grant.notes, ""))

    return GrantReport(grant=grant, findings=findings, plain_scopes=plain)


def check_all(grants: Iterable[Grant], **kwargs) -> list[GrantReport]:
    order = ["high", "medium", "low", "info"]
    reports = [check(g, **kwargs) for g in grants]
    reports.sort(key=lambda r: (order.index(r.level), r.grant.app_name.lower()))
    return reports
