"""Terraform (.tf) file parsing built on python-hcl2."""
import re
from pathlib import Path

import hcl2

RESOURCE_HEADER_RE = re.compile(
    r'^\s*resource\s+"([^"]+)"\s+"([^"]+)"\s*{', re.MULTILINE
)


def _line_for_resource(raw_text: str, resource_type: str, resource_name: str) -> int:
    pattern = re.compile(
        r'resource\s+"' + re.escape(resource_type) + r'"\s+"' + re.escape(resource_name) + r'"\s*{'
    )
    match = pattern.search(raw_text)
    if not match:
        return 1
    return raw_text.count("\n", 0, match.start()) + 1


def _unwrap(value):
    """hcl2 wraps nested blocks in single-item lists; unwrap scalars where sensible."""
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], (dict, str, int, float, bool)):
        return value[0]
    return value


def iter_resources(tf_path: Path):
    """Yield (resource_type, resource_name, config_dict, file_path, line_no) for each resource block."""
    raw_text = tf_path.read_text(encoding="utf-8", errors="replace")
    try:
        parsed = hcl2.loads(raw_text)
    except Exception as exc:  # malformed HCL - skip file but don't crash the whole scan
        print(f"  [!] Could not parse {tf_path}: {exc}")
        return
    for resource_block in parsed.get("resource", []):
        for resource_type, named in resource_block.items():
            for resource_name, config in named.items():
                flat_config = {k: _unwrap(v) for k, v in config.items()}
                line_no = _line_for_resource(raw_text, resource_type, resource_name)
                yield resource_type, resource_name, flat_config, str(tf_path), line_no


def find_tf_files(root: Path):
    return sorted(root.rglob("*.tf"))
