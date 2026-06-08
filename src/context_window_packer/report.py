import json


def render_bundle(plan):
    payload = {
        "metadata": {
            "generated_by": "context-window-packer",
            "format": "context-bundle",
            "budget": plan.budget,
            "used_tokens": plan.used_tokens,
            "selected_file_count": len(plan.selected),
            "excluded_file_count": len(plan.excluded),
            "warnings": list(plan.warnings),
            "findings": [
                {
                    "kind": item.kind,
                    "rule": item.rule,
                    "path": item.path,
                    "line": item.line,
                    "severity": item.severity,
                }
                for item in plan.findings
            ],
        },
        "files": [
            {
                "path": item.rel_path,
                "content": item.text,
                "tokens": item.token_count,
                "characters": item.char_count,
                "summary": item.summary,
                "reasons": list(item.reasons),
            }
            for item in plan.selected
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_manifest(plan):
    lines = [
        "# context-window-packer manifest",
        "# Generated from a packing plan. Non-comment lines can be reused with --manifest.",
        "# Budget: %s tokens" % plan.budget,
        "# Used: %s tokens" % plan.used_tokens,
        "# Selected files: %s" % len(plan.selected),
        "# Excluded files: %s" % len(plan.excluded),
    ]
    if plan.warnings:
        lines.append("# Warnings: %s" % "; ".join(plan.warnings))
    lines.extend(["", "# Selected context files"])
    if plan.selected:
        for item in plan.selected:
            lines.append(item.rel_path)
    else:
        lines.append("# No files selected. Adjust budget, allow rules, or manifest input.")

    over_budget = [item for item in plan.excluded if any("over budget" in reason for reason in item.excluded_reasons)]
    duplicate = [item for item in plan.excluded if item.duplicate_of]
    finding_paths = {finding.path for finding in plan.findings}
    sensitive = [item for item in plan.excluded if item.rel_path in finding_paths or item.findings]

    lines.extend(["", "# Maybe relevant but excluded by budget"])
    _append_commented_candidates(lines, over_budget[:20])
    lines.extend(["", "# Excluded near-duplicates"])
    _append_commented_candidates(lines, duplicate[:20])
    lines.extend(["", "# Excluded files with safety findings"])
    _append_commented_candidates(lines, sensitive[:20])
    lines.append("")
    return "\n".join(lines)


def render_json(plan):
    return json.dumps(plan.to_dict(), indent=2, ensure_ascii=False) + "\n"


def render_agent_pack(plan):
    lines = [
        "# Agent Context Pack",
        "",
        "## Budget",
        "",
        "- Budget: %s tokens" % plan.budget,
        "- Used: %s tokens" % plan.used_tokens,
        "- Selected files: %s" % len(plan.selected),
        "- Excluded files: %s" % len(plan.excluded),
        "",
        "## Copy Order",
        "",
    ]
    if not plan.selected:
        lines.append("No files selected. Revisit the budget, allow rules, or manifest before asking an agent to work.")
    for index, item in enumerate(plan.selected, start=1):
        lines.extend(
            [
                "%s. `%s`" % (index, item.rel_path),
                "   - Tokens: %s" % item.token_count,
                "   - Why: %s" % "; ".join(item.reasons),
                "   - Summary: %s" % item.summary,
            ]
        )
    lines.extend(["", "## Safety Notes", ""])
    if plan.findings:
        lines.append("Review these findings before sharing context with a remote model:")
        for finding in plan.findings:
            lines.append("- `%s:%s` [%s/%s] %s" % (finding.path, finding.line, finding.kind, finding.rule, finding.snippet))
    else:
        lines.append("No secret or PII findings were detected by the built-in rules.")
    if plan.warnings:
        lines.extend(["", "## Warnings", ""])
        for warning in plan.warnings:
            lines.append("- %s" % warning)
    lines.extend(["", "## Excluded But Maybe Relevant", ""])
    over_budget = [item for item in plan.excluded if any("over budget" in reason for reason in item.excluded_reasons)]
    for item in sorted(over_budget, key=lambda value: value.rel_path)[:10]:
        lines.append("- `%s`: %s" % (item.rel_path, "; ".join(item.excluded_reasons)))
    if not over_budget:
        lines.append("- No over-budget files were excluded.")
    lines.extend(
        [
            "",
            "## Prompt Starter",
            "",
            "Use the files in the copy order above as the initial repository context. Ask for any excluded file only when it is needed for the task, and do not paste files with unresolved safety findings until they are reviewed or redacted.",
        ]
    )
    return "\n".join(lines) + "\n"


def render_markdown(plan):
    lines = []
    lines.append("# Context Window Packing Plan")
    lines.append("")
    lines.append("- Budget: %s tokens" % plan.budget)
    lines.append("- Used: %s tokens" % plan.used_tokens)
    lines.append("- Selected files: %s" % len(plan.selected))
    lines.append("- Excluded files: %s" % len(plan.excluded))
    if plan.warnings:
        lines.append("- Warnings: %s" % ", ".join(plan.warnings))
    lines.append("")
    lines.append("## Selected")
    lines.append("")
    if not plan.selected:
        lines.append("No files selected.")
    for item in plan.selected:
        lines.append("### %s" % item.rel_path)
        lines.append("")
        lines.append("- Tokens: %s" % item.token_count)
        lines.append("- Score: %.3f" % item.score)
        lines.append("- Summary: %s" % item.summary)
        lines.append("- Why included: %s" % "; ".join(item.reasons))
        if item.findings:
            lines.append("- Findings: %s" % len(item.findings))
        if item.excerpt:
            lines.append("")
            lines.append("```text")
            lines.append(item.excerpt)
            lines.append("```")
        lines.append("")
    lines.append("## Excluded")
    lines.append("")
    if not plan.excluded:
        lines.append("No files excluded.")
    for item in sorted(plan.excluded, key=lambda value: value.rel_path):
        lines.append("- `%s`: %s" % (item.rel_path, "; ".join(item.excluded_reasons)))
    lines.append("")
    lines.append("## Findings")
    lines.append("")
    if not plan.findings:
        lines.append("No secret or PII findings.")
    for finding in plan.findings:
        lines.append(
            "- `%s:%s` [%s/%s] %s"
            % (finding.path, finding.line, finding.kind, finding.rule, finding.snippet)
        )
    lines.append("")
    lines.append("## How To Use This Plan")
    lines.append("")
    lines.append("Give the selected files to the agent first. Review findings before sharing content with remote services.")
    return "\n".join(lines) + "\n"


def _append_commented_candidates(lines, candidates):
    if not candidates:
        lines.append("# none")
        return
    seen = set()
    for item in candidates:
        if item.rel_path in seen:
            continue
        seen.add(item.rel_path)
        reasons = item.excluded_reasons or ["excluded"]
        lines.append("# %s  # %s" % (item.rel_path, "; ".join(reasons)))
