"""Core scan orchestration."""
import time
from pathlib import Path

from .parser import find_tf_files, iter_resources
from .rules import rules_for_resource_type


class ScanResult:
    def __init__(self):
        self.findings = []
        self.files_scanned = 0
        self.resources_scanned = 0
        self.duration_seconds = 0.0
        self.scanned_paths = []

    def add(self, finding):
        self.findings.append(finding)

    def by_severity(self):
        counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for f in self.findings:
            counts[f.severity.value] += 1
        return counts

    @property
    def passed(self) -> bool:
        """A scan 'fails' the build if any CRITICAL or HIGH findings exist."""
        return not any(f.severity.value in ("CRITICAL", "HIGH") for f in self.findings)


def scan_directory(target_dir: str) -> ScanResult:
    start = time.time()
    root = Path(target_dir)
    result = ScanResult()

    tf_files = find_tf_files(root)
    result.files_scanned = len(tf_files)
    result.scanned_paths = [str(p) for p in tf_files]

    for tf_file in tf_files:
        for resource_type, resource_name, config, file_path, line_no in iter_resources(tf_file):
            result.resources_scanned += 1
            for rule in rules_for_resource_type(resource_type):
                for finding in rule.check(resource_type, resource_name, config, file_path, line_no):
                    result.add(finding)

    result.findings.sort(key=lambda f: (f.severity.rank, f.file_path, f.line))
    result.duration_seconds = round(time.time() - start, 3)
    return result
