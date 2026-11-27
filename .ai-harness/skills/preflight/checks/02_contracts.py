"""Check 02: Immutability and error-handling hygiene across Flutter, Node, and Python."""

from __future__ import annotations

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
from models import CheckResult, CheckStatus, CheckViolation

VAR_FIELD = re.compile(r"^\s*var\s+[A-Za-z_]\w*\s*;", re.MULTILINE)
# Evita falsos positivos con la función builtin any() de Python
DYNAMIC = re.compile(r"\b(?:dynamic|any)\b(?!\s*\()")
EMPTY_CATCH = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}", re.DOTALL)
PRINT_LOG = re.compile(r"(?<![\w.])(?:print|console\.log)\s*\(")

CONTRACT_PATH_MARKERS = ("/domain/", "/data/", "/contracts/", "/services/", "/engine/", "/core/")
TEST_FILE_PATTERNS = ("_test.dart", ".test.ts", ".spec.ts", ".test.tsx", ".spec.tsx", "_test.py")


def _strip_comments_preserve_lines(content: str) -> str:
    """Reemplaza comentarios de línea y bloque por espacios conservando saltos de línea."""
    def _blank_block(match: re.Match[str]) -> str:
        return "".join("\n" if ch == "\n" else " " for ch in match.group(0))

    no_blocks = re.sub(r"/\*.*?\*/", _blank_block, content, flags=re.DOTALL)
    return re.sub(r"(?://|#).*$", "", no_blocks, flags=re.MULTILINE)


def _is_test_file(path: Path) -> bool:
    name = path.name
    return name.startswith("test_") or name.endswith(TEST_FILE_PATTERNS)


def run(scope_path: Path, strict: bool = False) -> CheckResult:
    start = time.perf_counter()
    violations: list[CheckViolation] = []
    root = find_project_root(scope_path)

    if root is None:
        return CheckResult(
            check_name="02_contracts",
            status=CheckStatus.WARNING,
            violations=[
                CheckViolation(
                    file_path=scope_path,
                    rule_id="PROJECT-MISSING",
                    message="No project manifest found. Contract checks were skipped.",
                )
            ],
            execution_time_ms=(time.perf_counter() - start) * 1000.0,
        )

    for path in source_files(root):
        if _is_test_file(path):
            continue
        raw_content = read_text(path)
        content = _strip_comments_preserve_lines(raw_content)
        relative = path.relative_to(root).as_posix()

        # Chequear inmutabilidad y tipado estricto en capas de dominio, contratos y núcleo
        if any(marker in relative for marker in CONTRACT_PATH_MARKERS):
            for match in VAR_FIELD.finditer(content):
                line = content[: match.start()].count("\n") + 1
                violations.append(
                    CheckViolation(
                        file_path=path,
                        line=line,
                        rule_id="MUTABLE-FIELD",
                        message="Mutable field declaration in domain/contract layer. Fields must be final / const.",
                    )
                )

            for match in DYNAMIC.finditer(content):
                line = content[: match.start()].count("\n") + 1
                violations.append(
                    CheckViolation(
                        file_path=path,
                        line=line,
                        rule_id="FORBIDDEN-DYNAMIC-ANY",
                        message="Forbidden 'dynamic' or 'any' type in domain/contract layer. Use strict typed models.",
                    )
                )

        # Chequear print / console.log en código de producción
        for match in PRINT_LOG.finditer(content):
            line = content[: match.start()].count("\n") + 1
            violations.append(
                CheckViolation(
                    file_path=path,
                    line=line,
                    rule_id="DEBUG-LOG",
                    message="Debug print/console.log left in production code. Use structured logger.",
                )
            )

        # Chequear bloques catch vacíos
        for match in EMPTY_CATCH.finditer(content):
            line = content[: match.start()].count("\n") + 1
            violations.append(
                CheckViolation(
                    file_path=path,
                    line=line,
                    rule_id="EMPTY-CATCH",
                    message="Empty catch block silently swallows errors. Handle or rethrow typed error.",
                )
            )

    return CheckResult(
        check_name="02_contracts",
        status=CheckStatus.FAILED if violations else CheckStatus.PASSED,
        violations=violations,
        execution_time_ms=(time.perf_counter() - start) * 1000.0,
    )
