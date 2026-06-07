import re


DEF_RE = re.compile(r"^\s*(def|class|function|const|let|var|export|interface|type)\s+([A-Za-z0-9_.$-]+)", re.MULTILINE)


def summarize_text(text, max_items):
    if not text:
        return "empty file"
    matches = DEF_RE.findall(text)
    names = []
    for kind, name in matches[:max_items]:
        names.append("%s %s" % (kind, name))
    if names:
        return "defines " + ", ".join(names)
    first_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith(("#", "//", "/*", "*")):
            first_lines.append(stripped)
        if len(first_lines) >= max_items:
            break
    if first_lines:
        joined = " | ".join(first_lines)
        if len(joined) > 180:
            joined = joined[:177] + "..."
        return joined
    return "comments or whitespace only"


def make_excerpt(text, max_chars):
    lines = []
    for line in text.splitlines():
        if not line.strip() and not lines:
            continue
        lines.append(line.rstrip())
        if sum(len(item) + 1 for item in lines) >= max_chars:
            break
    excerpt = "\n".join(lines).strip()
    if len(excerpt) > max_chars:
        excerpt = excerpt[:max_chars - 3] + "..."
    return excerpt
