"""Check SDD: Validación estructural OpenSpec + Spec Anchor (modules, changes, archive, templates)."""

import re
import time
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

RANGE_RULE_RE = re.compile(r"\b(BR|CT)-[A-Z0-9_-]*\d+\.\.\d+")
PLACEHOLDER_RE = re.compile(r"\bTODO\b|\[COMPLETAR", re.IGNORECASE)

CANONICAL_SECTIONS: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "Propósito",
        "SDD-MODULE-MISSING-PURPOSE",
        re.compile(r"^#{1,6}\s+(?:\d+\.\s*)?Prop[oó]sito\b", re.IGNORECASE | re.MULTILINE),
    ),
    (
        "Contratos",
        "SDD-MODULE-MISSING-CONTRACTS",
        re.compile(r"^#{1,6}\s+(?:\d+\.\s*)?Contratos\b", re.IGNORECASE | re.MULTILINE),
    ),
    (
        "Reglas de Negocio",
        "SDD-MODULE-MISSING-RULES",
        re.compile(r"^#{1,6}\s+(?:\d+\.\s*)?Reglas\s+de\s+Negocio\b", re.IGNORECASE | re.MULTILINE),
    ),
    (
        "Flujos",
        "SDD-MODULE-MISSING-FLOWS",
        re.compile(r"^#{1,6}\s+(?:\d+\.\s*)?Flujos\b", re.IGNORECASE | re.MULTILINE),
    ),
]


def _frontmatter_value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:[ \t]*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    raw = re.sub(r"\s+#.*$", "", match.group(1)).strip()
    return raw.strip("\"'")


def _has_implementation_map(content: str, map_heading: str) -> bool:
    if re.search(rf"^#{{1,6}}\s+(?:\d+\.\s*)?{re.escape(map_heading)}\b", content, re.IGNORECASE | re.MULTILINE):
        return True
    return bool(
        re.search(
            r"^#{1,6}\s+(?:\d+\.\s*)?Mapa\s+de\s+Implementaci[oó]n\b",
            content,
            re.IGNORECASE | re.MULTILINE,
        )
    )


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

            # 3a. Cabecera YAML obligatoria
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

            has_target_paths = bool(re.search(r"^target_paths:", content, re.MULTILINE))
            for req_key in ("version", "last_updated"):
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
            if not target_path_str and not has_target_paths:
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-MODULE-MISSING-METADATA",
                        message=f"El módulo '{mod_file.name}' no declara 'target_path' ni 'target_paths' en su cabecera YAML.",
                        severity="ERROR",
                    )
                )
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

            # 3b. Las 5 secciones canónicas
            for sec_name, rule_id, pattern in CANONICAL_SECTIONS:
                if not pattern.search(content):
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=mod_file,
                            rule_id=rule_id,
                            message=f"El módulo '{mod_file.name}' no contiene la sección canónica '{sec_name}'.",
                            severity="ERROR",
                        )
                    )

            if not _has_implementation_map(content, map_heading):
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-MODULE-MISSING-MAP",
                        message=f"El módulo '{mod_file.name}' no contiene la sección obligatoria '{map_heading}'.",
                        severity="ERROR",
                    )
                )

            # 3c. Prohibir rangos de reglas agrupadas (BR-001..010) y placeholders sin rellenar
            quality_severity = "ERROR" if strict else "WARNING"
            range_match = RANGE_RULE_RE.search(content)
            if range_match:
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-GROUPED-RULE-RANGE",
                        message=(
                            f"El módulo '{mod_file.name}' agrupa reglas en rango ('{range_match.group(0)}'). "
                            "Declara cada regla BR-*/CT-* individualmente."
                        ),
                        severity=quality_severity,
                    )
                )

            placeholder_match = PLACEHOLDER_RE.search(content)
            if placeholder_match:
                violations.append(
                    ValidationViolation(
                        component="sdd",
                        file_path=mod_file,
                        rule_id="SDD-UNFILLED-PLACEHOLDER",
                        message=(
                            f"El módulo '{mod_file.name}' contiene un placeholder sin rellenar "
                            f"('{placeholder_match.group(0)}')."
                        ),
                        severity=quality_severity,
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
                if not status or status not in VALID_PROPOSAL_STATUSES:
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=proposal_file,
                            rule_id="SDD-PROPOSAL-INVALID-STATUS",
                            message=(
                                f"Estado de propuesta '{status}' no válido. "
                                f"Permitidos: {', '.join(sorted(VALID_PROPOSAL_STATUSES))}."
                            ),
                            severity="ERROR",
                        )
                    )

                prop_module = _frontmatter_value(prop_content, "module")
                is_new_module = bool(re.search(r"nuevo\s+m[oó]dulo|\[\+\]\s*M[oó]dulo", prop_content, re.IGNORECASE))
                if prop_module and known_modules and prop_module not in known_modules and not is_new_module:
                    violations.append(
                        ValidationViolation(
                            component="sdd",
                            file_path=proposal_file,
                            rule_id="SDD-PROPOSAL-UNKNOWN-MODULE",
                            message=(
                                f"La propuesta '{change_folder.name}' referencia el módulo '{prop_module}', "
                                "que no existe en modules/."
                            ),
                            severity="ERROR" if strict else "WARNING",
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
                        message=f"El archivo 'tasks.md' de '{change_folder.name}' está vacío.",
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
