from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Finding:
    kind: str
    rule: str
    path: str
    line: int
    snippet: str
    severity: str = "medium"


@dataclass
class FileCandidate:
    path: str
    rel_path: str
    size: int
    text: str
    token_count: int = 0
    char_count: int = 0
    score: float = 1.0
    summary: str = ""
    excerpt: str = ""
    reasons: List[str] = field(default_factory=list)
    excluded_reasons: List[str] = field(default_factory=list)
    duplicate_of: Optional[str] = None
    findings: List[Finding] = field(default_factory=list)

    @property
    def included(self):
        return not self.excluded_reasons


@dataclass
class PackPlan:
    budget: int
    used_tokens: int
    selected: List[FileCandidate]
    excluded: List[FileCandidate]
    findings: List[Finding]
    warnings: List[str] = field(default_factory=list)

    def to_dict(self):
        return {
            "budget": self.budget,
            "used_tokens": self.used_tokens,
            "selected": [candidate_to_dict(item) for item in self.selected],
            "excluded": [candidate_to_dict(item) for item in self.excluded],
            "findings": [finding_to_dict(item) for item in self.findings],
            "warnings": list(self.warnings),
        }


def candidate_to_dict(candidate):
    return {
        "path": candidate.rel_path,
        "tokens": candidate.token_count,
        "characters": candidate.char_count,
        "score": round(candidate.score, 3),
        "summary": candidate.summary,
        "excerpt": candidate.excerpt,
        "reasons": list(candidate.reasons),
        "excluded_reasons": list(candidate.excluded_reasons),
        "duplicate_of": candidate.duplicate_of,
        "findings": [finding_to_dict(item) for item in candidate.findings],
    }


def finding_to_dict(finding):
    return {
        "kind": finding.kind,
        "rule": finding.rule,
        "path": finding.path,
        "line": finding.line,
        "snippet": finding.snippet,
        "severity": finding.severity,
    }


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def as_dict(value):
    if isinstance(value, dict):
        return value
    return {}


JsonDict = Dict[str, Any]
