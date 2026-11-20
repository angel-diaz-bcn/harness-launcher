"""Check SDD: Validación de la arquitectura OpenSpec + Spec Anchor (modules, changes, archive, templates)."""

import re
import time
import unicodedata
from pathlib import Path

try:
    from harness_config import harness_dir_of, load_config
    from models import SubCheckResult, ValidationStatus, ValidationViolation
except ImportError:
    from .models import (  # type: ignore[no-redef]
        SubCheckResult,
        ValidationStatus,
        ValidationViolation,
    )

VALID_PROPOSAL_STATUSES = {
    "PROPOSED",
    "APPROVED",
    "IMPLEMENTING",
    "CONSOLIDATED",
}

REQUIRED_TEMPLATES = {
    "module.template.md",
    "proposal.template.md",
    "tasks.template.md",
}

GROUPED_RANGE_RE = re.compile(r"\b(?:BR|CT)-[A-Z0-9_-]*\d+\.\.\d+")
PLACEHOLDER_RE = re.compile(r"(?:\bTODO\b|\[COMPLETAR\b)", re.IGNORECASE)
CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)


def _normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", without_accents).lower().strip()


def _frontmatter_value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip("\"'")


def _extract_headings(content: str) -> list[str]:
    stripped = CODE_BLOCK_RE.sub("", content)
    headings: list[str] = []
    for line in stripped.splitlines():
        m = re.match(r"^#{1,6}\s+(?:\d+\.\s*)?(.+)$", line.strip())
        if m:
            headings.append(_normalize_text(m.group(1)))
    return headings


def run(harness_root: Path, strict: bool = False, fix: bool = False) -> SubCheckResult:
    start_time = time.perf_counter()
    violations: list[ValidationViolation] = []

    config = load_config(harness_root)
    sdd_cfg = config.get("sdd", {})
    required_blocks = [str(name) for name in sdd_cfg.get("blocks", ["modules", "changes", "archive", "templates"])]
    map_heading = str(sdd_cfg.get("implementation_map_heading", "Mapa de implementación"))

    harness_dir = harness_dir_of(harness_root)
    sdd_dir = harness_dir / "sdd"
    workspace_root = harness_dir.parent

    if not sdd_dir.exists():
        violations.append(
            ValidationViolation(
                component="sdd",
                file_path=sdd_dir,
                rule_id="SDD-MISSING-ROOT",
                message="El directorio SDD '.ai-harness/sdd' no existe.",
                severity="ERROR",
            )
        )
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        return SubCheckResult(
            check_name="check_sdd",
            status=ValidationStatus.FAILED,
            violations=violations,
            execution_time_ms=elapsed_ms,
        )

    # 1. Verificar existencia de las carpetas canónicas OpenSpec
    for block_name in required_blocks:
        block_path = sdd_dir / block_name
        if not block_path.exists() or not block_path.is_dir():
            violations.append(
                ValidationViolation(
                    component="sdd",
                    file_path=block_path,
                    rule_id="SDD-MISSING-BLOCK-DIR",
                    message=f"Falta el directorio obligatorio de OpenSpec '{block_name}'.",
                    severity="ERROR",
                )
            )

    # 2. Verificar templates canónicos
    templates_dir = sdd_dir / "templates"
    if templates_dir.is_dir():
        for tmpl in REQUIRED_TEMPLATES:
            tmpl_path = templates_dir / tmpl
            if not tmpl_path.exists():
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=tmpl_path,
                        rule_id="SDD-MISSING-TEMPLATE",
                        message=f"Falta la plantilla obligatoria '{tmpl}' en templates/.",
                        severity="ERROR",
                    )
                )

    # 3. Auditar módulos vivos en modules/
    modules_dir = sdd_dir / "modules"
    known_modules: set[str] = set()
    norm_map_heading = _normalize_text(map_heading)

    required_sections = [
        ("proposito", "Propósito"),
        ("contratos", "Contratos"),
        ("reglas de negocio", "Reglas de Negocio"),
        ("flujos", "Flujos"),
        (norm_map_heading, map_heading),
    ]

    if modules_dir.is_dir():
        for mod_file in sorted(modules_dir.glob("*.md")):
            if mod_file.name in {"README.md", "INDEX.md"} or mod_file.name.startswith("."):
                continue

            content = mod_file.read_text(encoding="utf-8", errors="ignore")
            if not content.strip():
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-EMPTY-MODULE",
                        message=f"El módulo '{mod_file.name}' está vacío.",
                        severity="ERROR",
                    )
                )
                continue

            mod_id = _frontmatter_value(content, "module_id")
            if not mod_id or not mod_id.startswith("MOD-"):
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-MODULE-MISSING-ID",
                        message=f"El módulo '{mod_file.name}' debe declarar 'module_id: MOD-*' en su cabecera.",
                        severity="ERROR",
                    )
                )
            else:
                known_modules.add(mod_id)

            for req_key in ("target_path", "version", "last_updated"):
                if not _frontmatter_value(content, req_key):
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=mod_file,
                            rule_id="SDD-MODULE-MISSING-METADATA",
                            message=f"El módulo '{mod_file.name}' no declara '{req_key}' en su cabecera YAML.",
                            severity="ERROR",
                        )
                    )

            target_path_str = _frontmatter_value(content, "target_path")
            if target_path_str:
                target_p = workspace_root / target_path_str.strip().strip("\"'")
                if strict and not target_p.exists():
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=target_p,
                            rule_id="SDD-MODULE-TARGET-NOT-FOUND",
                            message=f"La ruta declarada '{target_path_str}' para el módulo '{mod_file.name}' no existe en disco.",
                            severity="ERROR",
                        )
                    )

            headings = _extract_headings(content)
            for norm_needle, label in required_sections:
                if not any(norm_needle in h for h in headings):
                    rule_id = "SDD-MODULE-MISSING-MAP" if norm_needle == norm_map_heading else "SDD-MODULE-MISSING-SECTION"
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=mod_file,
                            rule_id=rule_id,
                            message=f"El módulo '{mod_file.name}' no contiene la sección obligatoria '{label}'.",
                            severity="ERROR",
                        )
                    )

            content_no_code = CODE_BLOCK_RE.sub("", content)
            range_match = GROUPED_RANGE_RE.search(content_no_code)
            if range_match:
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-GROUPED-RULE-RANGE",
                        message=f"El módulo '{mod_file.name}' agrupa reglas en rango ('{range_match.group(0)}'); cada regla debe declararse individualmente.",
                        severity="ERROR" if strict else "WARNING",
                    )
                )

            placeholder_match = PLACEHOLDER_RE.search(content_no_code)
            if placeholder_match:
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-UNFILLED-PLACEHOLDER",
                        message=f"El módulo '{mod_file.name}' contiene marcadores sin completar ('{placeholder_match.group(0)}').",
                        severity="ERROR" if strict else "WARNING",
                    )
                )

    # 4. Auditar cambios activos en changes/
    changes_dir = sdd_dir / "changes"
    if changes_dir.is_dir():
        for change_folder in sorted(changes_dir.iterdir()):
            if not change_folder.is_dir() or change_folder.name.startswith("."):
                continue

            proposal_file = change_folder / "proposal.md"
            tasks_file = change_folder / "tasks.md"

            if not proposal_file.exists():
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=proposal_file,
                        rule_id="SDD-CHANGE-MISSING-PROPOSAL",
                        message=f"El cambio '{change_folder.name}' carece de 'proposal.md'.",
                        severity="ERROR",
                    )
                )
            else:
                prop_content = proposal_file.read_text(encoding="utf-8", errors="ignore")
                status = _frontmatter_value(prop_content, "status")
                if status and status not in VALID_PROPOSAL_STATUSES:
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=proposal_file,
                            rule_id="SDD-PROPOSAL-INVALID-STATUS",
                            message=f"Estado de propuesta '{status}' no válido. Permitidos: {', '.join(sorted(VALID_PROPOSAL_STATUSES))}.",
                            severity="ERROR",
                        )
                    )
                prop_module = _frontmatter_value(prop_content, "module")
                creates_new_module = (
                    "[+] Módulo" in prop_content
                    or _frontmatter_value(prop_content, "new_module") == "true"
                )
                if prop_module and known_modules and prop_module not in known_modules and not creates_new_module:
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=proposal_file,
                            rule_id="SDD-PROPOSAL-UNKNOWN-MODULE",
                            message=f"La propuesta '{change_folder.name}' referencia el módulo '{prop_module}', que no existe en modules/.",
                            severity="ERROR",
                        )
                    )

            if not tasks_file.exists():
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=tasks_file,
                        rule_id="SDD-CHANGE-MISSING-TASKS",
                        message=f"El cambio '{change_folder.name}' carece de 'tasks.md'.",
                        severity="ERROR",
                    )
                )
            elif not tasks_file.read_text(encoding="utf-8", errors="ignore").strip():
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=tasks_file,
                        rule_id="SDD-CHANGE-EMPTY-TASKS",
                        message=f"El archivo 'tasks.md' del cambio '{change_folder.name}' está vacío.",
                        severity="ERROR",
                    )
                )

    has_error = any(v.severity == "ERROR" for v in violations)
    has_warning = any(v.severity == "WARNING" for v in violations)

    if has_error or (strict and has_warning):
        status = ValidationStatus.FAILED
    elif has_warning:
        status = ValidationStatus.WARNING
    else:
        status = ValidationStatus.PASSED

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    return SubCheckResult(
        check_name="check_sdd",
        status=status,
        violations=violations,
        execution_time_ms=elapsed_ms,
    )
