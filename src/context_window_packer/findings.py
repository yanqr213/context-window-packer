import re

from .models import Finding


SECRET_PATTERNS = [
    ("secret", "private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "high"),
    ("secret", "aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "high"),
    ("secret", "jwt-like-token", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "high"),
    ("secret", "generic-secret-assignment", re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*['\"]?([^'\"\s]{12,})"), "medium"),
]

PII_PATTERNS = [
    ("pii", "email-address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "low"),
    ("pii", "phone-number", re.compile(r"\b(?:\+?\d[\d .()-]{7,}\d)\b"), "low"),
]


def scan_findings(candidate):
    findings = []
    for line_number, line in enumerate(candidate.text.splitlines(), 1):
        for kind, rule, pattern, severity in SECRET_PATTERNS + PII_PATTERNS:
            match = pattern.search(line)
            if match:
                findings.append(
                    Finding(
                        kind=kind,
                        rule=rule,
                        path=candidate.rel_path,
                        line=line_number,
                        snippet=redact(line.strip()),
                        severity=severity,
                    )
                )
    candidate.findings = findings
    return findings


def redact(text):
    text = re.sub(r"(?i)(api[_-]?key|secret|token|password)(\s*[:=]\s*['\"]?)([^'\"\s]+)", r"\1\2[redacted]", text)
    text = re.sub(r"\bAKIA[0-9A-Z]{16}\b", "[redacted-aws-key]", text)
    text = re.sub(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b", "[redacted-jwt]", text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b", "[redacted-email]@\\1", text)
    if len(text) > 160:
        text = text[:157] + "..."
    return text
