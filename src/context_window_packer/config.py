import json
import os


DEFAULT_IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "dist",
    "build",
    "cache",
    ".cache",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

DEFAULT_DENY_PATTERNS = [
    "*.pyc",
    "*.pyo",
    "*.so",
    "*.dll",
    "*.dylib",
    "*.exe",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.webp",
    "*.ico",
    "*.pdf",
    "*.zip",
    "*.tar",
    "*.gz",
    "*.woff",
    "*.woff2",
]

DEFAULT_EXTENSION_WEIGHTS = {
    ".py": 1.35,
    ".ts": 1.3,
    ".tsx": 1.3,
    ".js": 1.25,
    ".jsx": 1.25,
    ".go": 1.25,
    ".rs": 1.25,
    ".java": 1.15,
    ".kt": 1.15,
    ".rb": 1.15,
    ".php": 1.1,
    ".md": 1.0,
    ".toml": 1.05,
    ".yaml": 1.05,
    ".yml": 1.05,
    ".json": 0.95,
    ".txt": 0.75,
    ".lock": 0.25,
}

DEFAULT_PATH_WEIGHTS = {
    "src/**": 1.35,
    "lib/**": 1.2,
    "app/**": 1.2,
    "tests/**": 1.05,
    "test/**": 1.0,
    "docs/**": 0.85,
    "examples/**": 0.9,
    "**/README.md": 1.4,
    "README.md": 1.4,
    "pyproject.toml": 1.2,
    "package.json": 1.15,
}


def default_config():
    return {
        "allow": [],
        "deny": list(DEFAULT_DENY_PATTERNS),
        "ignore_dirs": sorted(DEFAULT_IGNORE_DIRS),
        "extension_weights": dict(DEFAULT_EXTENSION_WEIGHTS),
        "path_weights": dict(DEFAULT_PATH_WEIGHTS),
        "important": [],
        "duplicate_threshold": 0.9,
        "max_file_bytes": 512000,
        "summary_items": 5,
        "excerpt_chars": 1200,
    }


def load_config(path):
    config = default_config()
    if not path:
        return config
    with open(path, "r", encoding="utf-8") as handle:
        user_config = json.load(handle)
    merge_config(config, user_config)
    return config


def merge_config(config, user_config):
    for key in ["allow", "deny", "ignore_dirs", "important"]:
        if key in user_config:
            config[key] = list(user_config[key])
    for key in ["extension_weights", "path_weights"]:
        if key in user_config:
            merged = dict(config.get(key, {}))
            merged.update(user_config[key])
            config[key] = merged
    for key in ["duplicate_threshold", "max_file_bytes", "summary_items", "excerpt_chars"]:
        if key in user_config:
            config[key] = user_config[key]
    return config


def normalize_rel(path):
    return path.replace(os.sep, "/")
