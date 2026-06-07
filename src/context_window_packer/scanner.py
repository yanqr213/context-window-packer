import os

from .config import normalize_rel
from .filters import should_ignore_dir
from .models import FileCandidate


def scan(root, config):
    root = os.path.abspath(root)
    candidates = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [item for item in dirs if not should_ignore_dir(item, config)]
        for filename in sorted(files):
            path = os.path.join(current, filename)
            rel_path = normalize_rel(os.path.relpath(path, root))
            candidate = read_candidate(path, rel_path)
            if candidate is not None:
                candidates.append(candidate)
    return candidates


def scan_manifest(root, manifest_path, config):
    root = os.path.abspath(root)
    entries = load_manifest_entries(manifest_path)
    candidates = []
    for entry in entries:
        path = entry if os.path.isabs(entry) else os.path.join(root, entry)
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            continue
        rel_path = normalize_rel(os.path.relpath(path, root))
        parts = rel_path.split("/")
        if any(should_ignore_dir(part, config) for part in parts[:-1]):
            continue
        candidate = read_candidate(path, rel_path)
        if candidate is not None:
            candidates.append(candidate)
    return candidates


def load_manifest_entries(manifest_path):
    entries = []
    with open(manifest_path, "r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            entries.append(line)
    return entries


def read_candidate(path, rel_path):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    if b"\x00" in data[:4096]:
        return FileCandidate(path=path, rel_path=rel_path, size=size, text="", excluded_reasons=["binary file"])
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = data.decode("utf-8", errors="replace")
        except UnicodeDecodeError:
            return FileCandidate(path=path, rel_path=rel_path, size=size, text="", excluded_reasons=["unreadable text encoding"])
    return FileCandidate(path=path, rel_path=rel_path, size=size, text=text)
