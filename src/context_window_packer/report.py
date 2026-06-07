import json


def render_json(plan):
    return json.dumps(plan.to_dict(), indent=2, ensure_ascii=False) + "\n"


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
