import fnmatch
import os

from .duplicates import suppress_near_duplicates
from .estimator import estimate_tokens
from .filters import filter_candidate
from .findings import scan_findings
from .models import PackPlan
from .summarizer import make_excerpt, summarize_text


def build_plan(candidates, config, budget):
    all_findings = []
    for candidate in candidates:
        candidate.char_count = len(candidate.text)
        candidate.token_count = estimate_tokens(candidate.text)
        candidate.summary = summarize_text(candidate.text, int(config.get("summary_items", 5)))
        candidate.excerpt = make_excerpt(candidate.text, int(config.get("excerpt_chars", 1200)))
        filter_candidate(candidate, config)
        all_findings.extend(scan_findings(candidate))
        score_candidate(candidate, config)

    suppress_near_duplicates(candidates, float(config.get("duplicate_threshold", 0.9)))

    selectable = [item for item in candidates if not item.excluded_reasons]
    selectable.sort(key=ranking_key)

    selected = []
    used = 0
    excluded = [item for item in candidates if item.excluded_reasons]

    for candidate in selectable:
        if candidate.token_count == 0:
            candidate.excluded_reasons.append("empty token estimate")
            excluded.append(candidate)
            continue
        if used + candidate.token_count <= budget:
            selected.append(candidate)
            used += candidate.token_count
            candidate.reasons.append("fits budget with useful score")
        else:
            candidate.excluded_reasons.append(
                "over budget: needs %s tokens with %s remaining" % (candidate.token_count, max(0, budget - used))
            )
            excluded.append(candidate)

    warnings = []
    if not selected:
        warnings.append("no files selected")
    if any(item.findings for item in candidates):
        warnings.append("sensitive or personal data findings present")
    if sum(item.token_count for item in selectable) > budget:
        warnings.append("candidate set exceeds budget")
    return PackPlan(budget=budget, used_tokens=used, selected=selected, excluded=excluded, findings=all_findings, warnings=warnings)


def score_candidate(candidate, config):
    score = 1.0
    _, ext = os.path.splitext(candidate.rel_path)
    extension_weights = config.get("extension_weights", {})
    score *= float(extension_weights.get(ext.lower(), 1.0))
    for pattern, weight in config.get("path_weights", {}).items():
        if fnmatch.fnmatch(candidate.rel_path, pattern):
            score *= float(weight)
            candidate.reasons.append("path weight %s" % pattern)
    for pattern in config.get("important", []):
        if fnmatch.fnmatch(candidate.rel_path, pattern):
            score *= 2.0
            candidate.reasons.append("important rule %s" % pattern)
    if candidate.findings:
        score *= 0.4
        candidate.reasons.append("sensitive finding lowers priority")
    if candidate.token_count > 0:
        density = min(2.0, max(0.25, 800.0 / float(candidate.token_count)))
        score *= density
    candidate.score = score
    if not candidate.reasons:
        candidate.reasons.append("default repository relevance")


def ranking_key(candidate):
    cost = max(1, candidate.token_count)
    return (-(candidate.score / float(cost)), -candidate.score, candidate.rel_path)
