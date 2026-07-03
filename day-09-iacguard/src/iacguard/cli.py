"""IaCGuard command-line interface."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .scanner import scan_directory
from .reporters import RENDERERS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iacguard",
        description="IaCGuard - scan Terraform for AWS/Azure security misconfigurations.",
    )
    parser.add_argument("path", nargs="?", default=".", help="Directory to scan (default: current directory)")
    parser.add_argument(
        "-f", "--format", action="append", dest="formats",
        choices=list(RENDERERS.keys()), default=None,
        help="Output format(s). Repeatable. Default: terminal",
    )
    parser.add_argument("-o", "--output-dir", default="iacguard-reports",
                        help="Directory to write non-terminal reports into (default: iacguard-reports)")
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI color in terminal output")
    parser.add_argument("--fail-on", choices=["critical", "high", "medium", "low", "never"], default="high",
                        help="Minimum severity that causes a non-zero exit code (default: high)")
    parser.add_argument("--version", action="version", version=f"iacguard {__version__}")
    return parser


FAIL_THRESHOLD_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "never": 99}


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    formats = args.formats or ["terminal"]

    target = Path(args.path).resolve()
    if not target.exists():
        print(f"error: path not found: {target}", file=sys.stderr)
        return 2

    result = scan_directory(str(target))

    out_dir = Path(args.output_dir)
    for fmt in formats:
        render = RENDERERS[fmt]
        if fmt == "terminal":
            print(render(result, use_color=not args.no_color))
        elif fmt == "sarif":
            out_dir.mkdir(parents=True, exist_ok=True)
            content = render(result, repo_root=str(Path.cwd()))
            (out_dir / "scan-report.sarif").write_text(content)
            print(f"wrote {out_dir / 'scan-report.sarif'}")
        else:
            out_dir.mkdir(parents=True, exist_ok=True)
            ext = {"json": "json", "html": "html", "csv": "csv"}[fmt]
            content = render(result)
            (out_dir / f"scan-report.{ext}").write_text(content)
            print(f"wrote {out_dir / f'scan-report.{ext}'}")

    if args.fail_on == "never":
        return 0
    threshold = FAIL_THRESHOLD_RANK[args.fail_on]
    worst = min((f.severity.rank for f in result.findings), default=99)
    return 1 if worst <= threshold else 0


if __name__ == "__main__":
    sys.exit(main())
