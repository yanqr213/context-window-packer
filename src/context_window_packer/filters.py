import fnmatch
import os

from .config import normalize_rel


def matches_any(rel_path, patterns):
    normalized = normalize_rel(rel_path)
    for pattern in patterns:
        if fnmatch.fnmatch(normalized, pattern):
            return pattern
    return None


def should_ignore_dir(dirname, config):
    return dirname in set(config.get("ignore_dirs", []))


def filter_candidate(candidate, config):
    allow = config.get("allow", [])
    deny = config.get("deny", [])
    if allow and not matches_any(candidate.rel_path, allow):
        candidate.excluded_reasons.append("not matched by allow rules")
    denied_by = matches_any(candidate.rel_path, deny)
    if denied_by:
        candidate.excluded_reasons.append("denied by pattern %s" % denied_by)
    max_file_bytes = int(config.get("max_file_bytes", 512000))
    if candidate.size > max_file_bytes:
        candidate.excluded_reasons.append("larger than max_file_bytes")
    _, ext = os.path.splitext(candidate.rel_path)
    if ext.lower() in [".lock"]:
        candidate.reasons.append("low-value dependency lock file")
    return candidate
