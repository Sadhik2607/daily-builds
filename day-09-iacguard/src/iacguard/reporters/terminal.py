"""Colorized terminal reporter."""

COLORS = {
    "CRITICAL": "\033[1;41m",  # bold white-on-red
    "HIGH": "\033[1;31m",      # bold red
    "MEDIUM": "\033[1;33m",    # bold yellow
    "LOW": "\033[1;36m",       # bold cyan
}
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"


def _c(text, code):
    return f"{code}{text}{RESET}"


def render(result, use_color: bool = True) -> str:
    lines = []
    lines.append(_c("IaCGuard - Infrastructure-as-Code Security Scan", BOLD))
    lines.append(f"Files scanned: {result.files_scanned}   Resources scanned: {result.resources_scanned}"
                 f"   Duration: {result.duration_seconds}s")
    lines.append("-" * 72)

    if not result.findings:
        lines.append(_c("No findings. All scanned resources passed every rule.", COLORS["LOW"] if use_color else ""))
    else:
        for f in result.findings:
            sev = f.severity.value
            color = COLORS[sev] if use_color else ""
            header = f"[{sev}] {f.rule_id}  {f.title}"
            lines.append(_c(header, color) if use_color else header)
            lines.append(f"  resource: {f.resource_type}.{f.resource_name}")
            lines.append(f"  location: {f.file_path}:{f.line}")
            lines.append(f"  fix:      {f.remediation}")
            lines.append("")

    counts = result.by_severity()
    lines.append("-" * 72)
    summary = "  ".join(f"{k}: {v}" for k, v in counts.items())
    lines.append(f"Summary -> {summary}")
    status = "PASS" if result.passed else "FAIL"
    status_color = COLORS["LOW"] if result.passed else COLORS["CRITICAL"]
    lines.append(_c(f"Build status: {status}", status_color) if use_color else f"Build status: {status}")
    return "\n".join(lines)
