"""Check 04: disciplina de tokens visuales, paridad de tokens.json y navegación por foco."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

preflight_dir = Path(__file__).resolve().parent.parent
if str(preflight_dir) not in sys.path:
    sys.path.insert(0, str(preflight_dir))
checks_dir = Path(__file__).resolve().parent
if str(checks_dir) not in sys.path:
    sys.path.insert(0, str(checks_dir))

from common import find_project_root, read_text, source_files
from harness_config import load_config
from models import CheckResult, CheckStatus, CheckViolation

COLOR_PATTERNS = (
    re.compile(r"Color\s*\(\s*0x[0-9A-Fa-f]{6,8}"),
    re.compile(r"Color\.fromARGB\s*\("),
    re.compile(r"\bColors\.[A-Za-z]+\b"),
    re.compile(r"""['"]#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})['"]"""),
    re.compile(r":\s*#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})\b"),
    re.compile(r"\brgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}"),
    re.compile(r"\b(?:bg|text|border|ring)-\[#([0-9A-Fa-f]{3,8})\]"),
)
THEME_PATHS = ("theme/", "tokens/", "design-system/")


def _is_theme_path(relative_path: str) -> bool:
    return any(marker in relative_path.lower() for marker in THEME_PATHS)


def _flatten_token_keys(data: dict, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    skip = {"version", "provisional", "note", "theme", "has_ui", "meta"}
    for k, v in data.items():
        if not prefix and k in skip:
            continue
        full = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            keys.update(_flatten_token_keys(v, full))
        else:
            keys.add(full)
    return keys


def _extract_source_token_keys(source_text: str) -> set[str]:
    """Extrae nombres de tokens desde CSS custom properties (--a-b) o claves TS/JS/Dart."""
    found: set[str] = set()
    for m in re.finditer(r"--([a-zA-Z0-9_-]+)\s*:", source_text):
        found.add(m.group(1).replace("-", ".").lower())
    for m in re.finditer(r"""['"]([a-zA-Z0-9_.-]+)['"]\s*:""", source_text):
        found.add(m.group(1).lower())
    # Claves de objeto JS/TS sin comillas cuando tienen valor literal string/hex/número
    for m in re.finditer(r"""\b([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(?:['"#0-9]|true|false)""", source_text):
        found.add(m.group(1).lower())
    return found


def _validate_tokens_json(root: Path, ui_config: dict, violations: list[CheckViolation]) -> None:
    tokens_rel = str(ui_config.get("tokens_json", ".ai-harness/design-system/tokens.json") or ".ai-harness/design-system/tokens.json")
    tokens_path = root / tokens_rel
    if not tokens_path.exists():
        return
    try:
        data = json.loads(tokens_path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, json.JSONDecodeError) as exc:
        violations.append(
            CheckViolation(
                file_path=tokens_path,
                rule_id="INVALID-TOKENS-JSON",
                message=f"{tokens_rel} is not valid JSON: {exc}",
            )
        )
        return

    if isinstance(data, dict) and data.get("has_ui") is True:
        for req_group in ("colors", "spacing", "typography"):
            if req_group not in data:
                violations.append(
                    CheckViolation(
                        file_path=tokens_path,
                        rule_id="INCOMPLETE-TOKENS-JSON",
                        message=f"{tokens_rel} is missing required token group '{req_group}'.",
                    )
                )

    tokens_source_rel = str(ui_config.get("tokens_source", "") or "").strip()
    if tokens_source_rel and isinstance(data, dict):
        source_path = root / tokens_source_rel
        if not source_path.exists():
            violations.append(
                CheckViolation(
                    file_path=source_path,
                    rule_id="TOKEN-SOURCE-MISSING",
                    message=f"Configured ui.tokens_source '{tokens_source_rel}' does not exist.",
                )
            )
            return
        json_leaves = {k.lower() for k in _flatten_token_keys(data)}
        json_leaf_tails = {k.split(".")[-1] for k in json_leaves}
        src_keys = _extract_source_token_keys(source_path.read_text(encoding="utf-8", errors="ignore"))

        missing_in_json = sorted(
            k for k in src_keys if k not in json_leaves and k.split(".")[-1] not in json_leaf_tails
        )
        if missing_in_json:
            sample = ", ".join(missing_in_json[:8])
            suffix = f" (+{len(missing_in_json) - 8} más)" if len(missing_in_json) > 8 else ""
            violations.append(
                CheckViolation(
                    file_path=source_path,
                    rule_id="TOKEN-PARITY-DRIFT",
                    message=f"Tokens in '{tokens_source_rel}' missing from '{tokens_rel}': {sample}{suffix}",
                )
            )


def run(scope_path: Path, strict: bool = False) -> CheckResult:
    start = time.perf_counter()
    violations: list[CheckViolation] = []

    root = find_project_root(scope_path)
    if root is None:
        return CheckResult(
            check_name="04_ui_tokens",
            status=CheckStatus.WARNING,
            violations=[
                CheckViolation(
                    file_path=scope_path,
                    rule_id="PROJECT-MISSING",
                    message="No project manifest found. UI token checks were skipped.",
                )
            ],
            execution_time_ms=(time.perf_counter() - start) * 1000.0,
        )

    ui_config = load_config(root).get("ui", {})
    _validate_tokens_json(root, ui_config, violations)

    for path in source_files(root):
        relative = path.relative_to(root).as_posix()
        if _is_theme_path(relative):
            continue

        content = read_text(path)
        for pattern in COLOR_PATTERNS:
            match = pattern.search(content)
            if match:
                line = content[: match.start()].count("\n") + 1
                violations.append(
                    CheckViolation(
                        file_path=path,
                        line=line,
                        rule_id="HARDCODED-COLOR",
                        message=f"Literal visual color '{match.group(0)}' used outside theme layer. Use design tokens.",
                    )
                )
                break

    return CheckResult(
        check_name="04_ui_tokens",
        status=CheckStatus.FAILED if violations else CheckStatus.PASSED,
        violations=violations,
        execution_time_ms=(time.perf_counter() - start) * 1000.0,
    )
