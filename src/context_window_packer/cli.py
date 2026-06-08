import argparse
import os
import sys

from . import __version__
from .config import load_config
from .report import render_agent_pack, render_bundle, render_json, render_manifest, render_markdown
from .scanner import scan, scan_manifest
from .selector import build_plan


def build_parser():
    parser = argparse.ArgumentParser(
        prog="context-window-packer",
        description="Build an offline context window packing plan for AI coding agents.",
    )
    parser.add_argument("root", nargs="?", default=".", help="Repository root to scan.")
    parser.add_argument("--manifest", help="Text manifest with one path per line.")
    parser.add_argument("--config", help="JSON rule configuration.")
    parser.add_argument("--budget", type=int, default=8000, help="Token budget for selected context.")
    parser.add_argument(
        "--format",
        choices=["markdown", "json", "agent", "bundle", "manifest"],
        default="markdown",
        help="Output format.",
    )
    parser.add_argument("--output", help="Write report to this path.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero for findings, empty selection, or over-budget warnings.")
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def run(argv):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.budget < 1:
        parser.error("--budget must be positive")

    config = load_config(args.config)
    root = os.path.abspath(args.root)
    candidates = scan_manifest(root, args.manifest, config) if args.manifest else scan(root, config)
    plan = build_plan(candidates, config, args.budget)
    if args.format == "json":
        content = render_json(plan)
    elif args.format == "bundle":
        content = render_bundle(plan)
    elif args.format == "agent":
        content = render_agent_pack(plan)
    elif args.format == "manifest":
        content = render_manifest(plan)
    else:
        content = render_markdown(plan)

    if args.output:
        parent = os.path.dirname(os.path.abspath(args.output))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(content)
    else:
        sys.stdout.write(content)

    if args.check:
        if plan.findings or not plan.selected or "candidate set exceeds budget" in plan.warnings:
            return 2
    return 0


def main():
    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
