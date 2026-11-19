"""sync-sdd: sensor determinista OpenSpec + Spec Anchor para módulos vivos, mapas y anclas @sdd."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

current_dir = Path(__file__).resolve().parent
harness_dir = current_dir.parent.parent
workspace_root = harness_dir.parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

skills_dir = current_dir.parent
if str(skills_dir) not in sys.path:
    sys.path.insert(0, str(skills_dir))

from harness_config import load_config, require_dependencies

require_dependencies()

from models import SddSyncItem, SddSyncReport

STATE_PATH = harness_dir / "memory" / "sync-state.json"

IGNORED_DIRS = {
    "__pycache__",
    ".git",
    "node_modules",
    ".dart_tool",
    "build",
    "dist",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".idea",
    ".vscode",
}

TEXT_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".dart",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".swift",
    ".cs",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".yaml",
    ".yml",
    ".sh",
    ".ps1",
    ".sql",
}

ANCHOR_RE = re.compile(
    r"(?://|#)\s*@sdd\s+(?:(MOD-[a-zA-Z0-9_-]+):)?((?:BR|CT)-[A-Z0-9_-]+)"
)
SPEC_ID_RE = re.compile(r"\b((?:BR|CT)-[A-Z0-9_-]*\d+)\b")
RANGE_RE = re.compile(r"\b(?:BR|CT)-[A-Z0-9_-]*\d+\.\.\d+")


def _value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip("\"'")


def _strip_fenced_code(content: str) -> str:
    return re.sub(r"```.*?```", "", content, flags=re.DOTALL)


def _extract_spec_ids(content: str) -> set[str]:
    """Extrae los IDs individuales BR-* y CT-* definidos en el módulo (fuera de bloques de código)."""
    clean = _strip_fenced_code(content)
    # Eliminar posibles rangos para no registrar falsos IDs
    clean = RANGE_RE.sub("", clean)
    return set(SPEC_ID_RE.findall(clean))


def _extract_spec_rules_with_severity(content: str) -> dict[str, str]:
    """Extrae todos los IDs BR-* (CRITICAL/WARNING/INFO) y CT-* (CONTRACT) del módulo."""
    clean = _strip_fenced_code(content)
    rules: dict[str, str] = {}
    for line in clean.splitlines():
        if RANGE_RE.search(line):
            continue
        sev_match = re.search(r"\b(CRITICAL|WARNING|INFO)\b", line, re.IGNORECASE)
        br_sev = sev_match.group(1).upper() if sev_match else "UNSPECIFIED"
        for match in SPEC_ID_RE.finditer(line):
            spec_id = match.group(1)
            if spec_id.startswith("CT-"):
                rules.setdefault(spec_id, "CONTRACT")
            elif spec_id.startswith("BR-"):
                rules[spec_id] = br_sev
    return rules


def _hash_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _hash_target(path: Path) -> str:
    """Calcula hash determinista de un archivo o árbol de directorio."""
    if not path.exists():
        return ""
    if path.is_file():
        return _hash_file(path)

    digest = hashlib.sha256()
    files: list[Path] = []
    for item in path.rglob("*"):
        if any(part in IGNORED_DIRS for part in item.parts):
            continue
        if item.is_file():
            files.append(item)

    files.sort(key=lambda p: p.relative_to(path).as_posix())
    for file_path in files:
        rel = file_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(b"\0")
        digest.update(file_path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _is_placeholder_cell(cell: str) -> bool:
    c = cell.strip()
    if not c or c in {"—", "-", "N/A", "n/a", "TBD"}:
        return True
    if any(tok in c for tok in ("...", "[", "]", "<", ">", "nombre.ext", "operacion.ext", "ruta_o_capa")):
        return True
    return False


def _parse_implementation_map(content: str, map_heading: str) -> list[tuple[str, str]]:
    """Extrae pares (simbolo, ruta_en_disco) de la tabla bajo Mapa de Implementación."""
    heading_pattern = re.compile(
        rf"^#{{1,6}}\s+(?:\d+\.\s*)?{re.escape(map_heading)}\s*$",
        re.IGNORECASE | re.MULTILINE,
    )
    match = heading_pattern.search(content)
    if not match:
        # Fallback tolerante a tilde/mayúsculas
        match = re.search(
            r"^#{1,6}\s+(?:\d+\.\s*)?Mapa\s+de\s+Implementaci[oó]n\s*$",
            content,
            re.IGNORECASE | re.MULTILINE,
        )
    if not match:
        return []

    section_rest = content[match.end():]
    next_heading = re.search(r"^#{1,6}\s+", section_rest, re.MULTILINE)
    section_body = section_rest[: next_heading.start()] if next_heading else section_rest

    rows: list[list[str]] = []
    for line in section_body.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [c.strip().strip("`") for c in stripped.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells if c):
            continue
        rows.append(cells)

    if len(rows) < 2:
        return []

    header = [h.lower() for h in rows[0]]
    path_idx = next((i for i, h in enumerate(header) if "ruta" in h or "path" in h or "disco" in h), 2)
    sym_idx = next((i for i, h in enumerate(header) if "símbolo" in h or "simbolo" in h or "symbol" in h), 1)

    entries: list[tuple[str, str]] = []
    for row in rows[1:]:
        if len(row) <= path_idx:
            continue
        raw_path = row[path_idx].strip()
        raw_sym = row[sym_idx].strip() if len(row) > sym_idx else ""
        if _is_placeholder_cell(raw_path):
            continue
        entries.append((raw_sym, raw_path))
    return entries


def _scan_sdd_anchors(target_path: Path, default_mod_id: str) -> list[dict[str, str]]:
    """Escanea comentarios @sdd en archivos de código dentro de target_path."""
    if not target_path.exists():
        return []

    candidates: list[Path] = []
    if target_path.is_file():
        candidates.append(target_path)
    else:
        for item in sorted(target_path.rglob("*")):
            if any(part in IGNORED_DIRS for part in item.parts):
                continue
            if item.is_file() and item.suffix.lower() in TEXT_EXTENSIONS:
                candidates.append(item)

    found: list[dict[str, str]] = []
    for file_path in candidates:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        rel = file_path.relative_to(workspace_root).as_posix()
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in ANCHOR_RE.finditer(line):
                mod_ref = match.group(1) or default_mod_id
                anchor_id = match.group(2)
                found.append(
                    {
                        "file": rel,
                        "line": str(lineno),
                        "module": mod_ref,
                        "anchor_id": anchor_id,
                    }
                )
    return found


def _load_state() -> dict:
    if not STATE_PATH.exists():
        return {"version": 2, "modules": {}}
    try:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"version": 2, "modules": {}}
    if not isinstance(state, dict):
        return {"version": 2, "modules": {}}
    return state


def _save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(
        json.dumps(state, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def count_tasks(tasks_content: str) -> tuple[int, int]:
    """Devuelve (pendientes, completadas)."""
    pending = len(re.findall(r"-\s*\[\s*\]", tasks_content))
    completed = len(re.findall(r"-\s*\[[xX]\]", tasks_content))
    return pending, completed


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenSpec + Spec Anchor SDD sync auditor")
    parser.add_argument("--json", action="store_true", help="Emitir informe JSON")
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Registrar hashes actuales de specs y targets como línea base",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Modo verificación estricta de deriva sin modificar sync-state.json",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Valida también símbolos en archivos y falla ante cualquier advertencia o tarea pendiente",
    )
    parser.add_argument(
        "--tier",
        choices=["fast", "standard", "core"],
        default="standard",
        help="Nivel de rigurosidad del cambio",
    )
    args = parser.parse_args()

    config = load_config(harness_dir)
    sdd_cfg = config.get("sdd", {})
    map_heading = str(sdd_cfg.get("implementation_map_heading", "Mapa de implementación"))
    require_all_anchors = bool(
        sdd_cfg.get("require_all_anchors", sdd_cfg.get("require_critical_anchors", False))
    )

    sdd_dir = harness_dir / "sdd"
    modules_dir = sdd_dir / "modules"
    changes_dir = sdd_dir / "changes"

    previous_state = _load_state()
    next_state = {"version": 2, "modules": dict(previous_state.get("modules", {}))}

    # Paso 1: Cargar metadatos e IDs de todos los módulos vivos
    raw_modules: list[dict] = []
    module_ids_map: dict[str, set[str]] = {}

    if modules_dir.is_dir():
        for mod_path in sorted(modules_dir.glob("*.md")):
            if mod_path.name in {"README.md", "INDEX.md"} or mod_path.name.startswith("."):
                continue
            content = mod_path.read_text(encoding="utf-8", errors="ignore")
            mod_id = _value(content, "module_id") or mod_path.stem
            target_str = _value(content, "target_path") or ""
            version = _value(content, "version") or "1.0.0"
            defined_ids = _extract_spec_ids(content)
            spec_rules = _extract_spec_rules_with_severity(content)
            module_ids_map[mod_id] = defined_ids
            raw_modules.append(
                {
                    "path": mod_path,
                    "content": content,
                    "mod_id": mod_id,
                    "target_str": target_str,
                    "version": version,
                    "spec_rules": spec_rules,
                }
            )

    items: list[SddSyncItem] = []
    drift_modules: list[str] = []
    all_missing_map_paths: list[dict[str, str]] = []
    all_missing_symbols: list[dict[str, str]] = []
    all_orphan_anchors: list[dict[str, str]] = []
    all_unanchored_rules: list[dict[str, str]] = []
    seen_anchors: set[tuple[str, str, str, str]] = set()
    anchored_ids_by_module: dict[str, set[str]] = {}
    scanned_anchors_by_mod: dict[str, list[dict[str, str]]] = {}

    # Pre-escaneo de anclas @sdd en todos los target_path para soportar anclas cruzadas MOD-x:BR-y
    for mod in raw_modules:
        mod_id = mod["mod_id"]
        target_str = mod["target_str"]
        target_path = workspace_root / target_str if target_str else None
        anchors = _scan_sdd_anchors(target_path, mod_id) if (target_path and target_path.exists()) else []
        scanned_anchors_by_mod[mod_id] = anchors
        for anchor in anchors:
            anchored_ids_by_module.setdefault(anchor["module"], set()).add(anchor["anchor_id"])

    # Paso 2: Auditar cada módulo vivo
    for mod in raw_modules:
        mod_path: Path = mod["path"]
        content: str = mod["content"]
        mod_id: str = mod["mod_id"]
        target_str: str = mod["target_str"]
        version: str = mod["version"]

        target_path = workspace_root / target_str if target_str else None
        has_target = target_path.exists() if target_path else False

        mod_hash = _hash_file(mod_path)
        target_hash = _hash_target(target_path) if has_target and target_path else ""
        prev = previous_state.get("modules", {}).get(mod_id)

        # 2a. Validar rutas y símbolos del Mapa de Implementación
        mod_missing_paths: list[str] = []
        mod_missing_symbols: list[str] = []
        for sym, rel_disk_path in _parse_implementation_map(content, map_heading):
            disk_file = workspace_root / rel_disk_path
            if not disk_file.exists():
                mod_missing_paths.append(rel_disk_path)
                all_missing_map_paths.append({"module": mod_id, "path": rel_disk_path})
            elif args.strict and sym and not _is_placeholder_cell(sym):
                clean_sym = sym.split("::")[-1].strip()
                if disk_file.is_file():
                    file_text = disk_file.read_text(encoding="utf-8", errors="ignore")
                    if clean_sym and clean_sym not in file_text:
                        mod_missing_symbols.append(f"{rel_disk_path}::{clean_sym}")
                        all_missing_symbols.append(
                            {"module": mod_id, "path": rel_disk_path, "symbol": clean_sym}
                        )

        # 2b. Auditar anclas semánticas @sdd en target_path (huérfanas y reglas CRITICAL sin ancla)
        mod_orphans: list[dict[str, str]] = []
        if has_target and target_path:
            for anchor in scanned_anchors_by_mod.get(mod_id, []):
                key = (anchor["file"], anchor["line"], anchor["module"], anchor["anchor_id"])
                known_ids = module_ids_map.get(anchor["module"])
                if known_ids is None or anchor["anchor_id"] not in known_ids:
                    orphan_entry = {
                        "rule_id": "SDD-ORPHAN-ANCHOR",
                        "module": anchor["module"],
                        "anchor_id": anchor["anchor_id"],
                        "file": anchor["file"],
                        "line": anchor["line"],
                    }
                    mod_orphans.append(orphan_entry)
                    if key not in seen_anchors:
                        seen_anchors.add(key)
                        all_orphan_anchors.append(orphan_entry)

        mod_unanchored_rules: list[str] = []
        if has_target and target_path:
            anchored_for_mod = anchored_ids_by_module.get(mod_id, set())
            for spec_id, sev in sorted(mod["spec_rules"].items()):
                if spec_id not in anchored_for_mod:
                    mod_unanchored_rules.append(f"{spec_id} [{sev}]")
                    all_unanchored_rules.append(
                        {
                            "rule_id": "SDD-UNANCHORED-SPEC",
                            "module": mod_id,
                            "spec_id": spec_id,
                            "severity": sev,
                            "target": target_str,
                        }
                    )

        # 2c. Control de deriva por hash (Spec Anchor)
        drift_detected = False
        drift_reason = ""

        if not target_str:
            state = "N/A"
            details = "Módulo sin target_path declarado"
        elif not has_target:
            state = "MISSING"
            details = f"El target '{target_str}' no existe en disco"
        elif args.baseline:
            state = "PRESENT"
            details = "Línea base (spec + target) registrada"
        elif prev is None:
            if args.check or args.strict:
                state = "DIVERGED"
                drift_detected = True
                drift_reason = "Sin línea base previa en memory/sync-state.json"
                details = "Sin línea base previa. Ejecuta: python .ai-harness/skills/sync-sdd/runner.py --baseline"
                drift_modules.append(mod_id)
            else:
                state = "PRESENT"
                details = "Target existe sin línea base previa (registrado automáticamente)"
        else:
            spec_changed = prev.get("mod_hash") != mod_hash
            code_changed = prev.get("target_hash", "") != target_hash
            if spec_changed or code_changed:
                state = "DIVERGED"
                drift_detected = True
                reasons = []
                if spec_changed:
                    reasons.append("spec modificada")
                if code_changed:
                    reasons.append("código en target_path modificado")
                drift_reason = " y ".join(reasons)
                details = (
                    f"Deriva detectada ({drift_reason}) respecto a la línea base. "
                    "Actualiza la spec / consolida con consolidate-change y refresca con --baseline."
                )
                drift_modules.append(mod_id)
            else:
                state = "PRESENT"
                details = "Módulo sincronizado con código y línea base"

        if mod_missing_paths:
            details += f" | Rutas rotas en Mapa de Implementación: {', '.join(mod_missing_paths)}"
        if mod_orphans:
            orphan_ids = ", ".join(f"{o['anchor_id']} ({o['file']}:{o['line']})" for o in mod_orphans)
            details += f" | Anclas @sdd huérfanas [SDD-ORPHAN-ANCHOR]: {orphan_ids}"
        if mod_unanchored_rules:
            details += (
                f" | Reglas/Contratos sin ancla @sdd [SDD-UNANCHORED-SPEC]: "
                f"{', '.join(mod_unanchored_rules)}"
            )

        if args.baseline or (state == "PRESENT" and prev is None and not args.check):
            next_state["modules"][mod_id] = {
                "mod_hash": mod_hash,
                "target_hash": target_hash,
                "version": version,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }

        items.append(
            SddSyncItem(
                item_type="module",
                item_id=mod_id,
                path=mod_path.relative_to(workspace_root).as_posix(),
                target=target_str,
                status="ACTIVE",
                sync_state=state,
                details=details,
                drift_detected=drift_detected,
                drift_reason=drift_reason,
                missing_map_paths=mod_missing_paths,
                missing_symbols=mod_missing_symbols,
                orphan_anchors=mod_orphans,
                unanchored_rules=mod_unanchored_rules,
            )
        )

    # Paso 3: Auditar Cambios Activos en changes/
    pending_changes: list[dict[str, object]] = []
    if changes_dir.is_dir():
        for change_dir in sorted(changes_dir.iterdir()):
            if not change_dir.is_dir() or change_dir.name.startswith("."):
                continue

            prop_path = change_dir / "proposal.md"
            tasks_path = change_dir / "tasks.md"

            status = "PROPOSED"
            if prop_path.exists():
                prop_content = prop_path.read_text(encoding="utf-8", errors="ignore")
                status = _value(prop_content, "status") or "PROPOSED"

            pending, completed = 0, 0
            if tasks_path.exists():
                tasks_content = tasks_path.read_text(encoding="utf-8", errors="ignore")
                pending, completed = count_tasks(tasks_content)

            if pending > 0:
                state = "PENDING_TASKS"
                details = f"{pending} tareas pendientes ([ ]), {completed} completadas"
                pending_changes.append(
                    {
                        "change_id": change_dir.name,
                        "status": status,
                        "pending_tasks": pending,
                        "completed_tasks": completed,
                    }
                )
            elif completed > 0 and pending == 0:
                state = "READY_TO_CONSOLIDATE"
                details = f"Todas las tareas ({completed}) completadas. Listo para /consolidate-change"
            else:
                state = "N/A"
                details = "Sin tareas ejecutables registradas"

            items.append(
                SddSyncItem(
                    item_type="change",
                    item_id=change_dir.name,
                    path=change_dir.relative_to(workspace_root).as_posix(),
                    status=status,
                    sync_state=state,
                    details=details,
                    pending_tasks=pending,
                    completed_tasks=completed,
                )
            )

    if not args.check:
        _save_state(next_state)

    total_modules = sum(1 for i in items if i.item_type == "module")
    total_changes = sum(1 for i in items if i.item_type == "change")
    present_cnt = sum(1 for i in items if i.sync_state == "PRESENT")
    pending_cnt = sum(1 for i in items if i.sync_state == "PENDING_TASKS")
    diverged_cnt = sum(1 for i in items if i.sync_state == "DIVERGED")
    missing_cnt = sum(1 for i in items if i.sync_state == "MISSING")

    # Criterio de éxito
    is_fast_info = args.tier == "fast" and not args.check and not args.strict
    if is_fast_info:
        is_success = True
    else:
        has_hash_drift = diverged_cnt > 0 or missing_cnt > 0
        has_map_errors = len(all_missing_map_paths) > 0 or (args.strict and len(all_missing_symbols) > 0)
        has_orphans = len(all_orphan_anchors) > 0
        has_unanchored_specs = (args.strict or require_all_anchors) and len(all_unanchored_rules) > 0
        has_blocking_tasks = (
            any(i.sync_state == "PENDING_TASKS" and (args.strict or i.status == "IMPLEMENTING") for i in items)
        )
        is_success = not (
            has_hash_drift or has_map_errors or has_orphans or has_unanchored_specs or has_blocking_tasks
        )

    report = SddSyncReport(
        modules_checked=total_modules,
        total_modules=total_modules,
        total_changes=total_changes,
        present=present_cnt,
        pending=pending_cnt,
        diverged=diverged_cnt,
        drift_detected=len(drift_modules) > 0,
        drift_modules=drift_modules,
        missing_map_paths=all_missing_map_paths,
        missing_symbols=all_missing_symbols,
        orphan_anchors=all_orphan_anchors,
        unanchored_rules=all_unanchored_rules,
        pending_changes=pending_changes,
        items=items,
        is_successful=is_success,
    )

    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        print("OPENSPEC + SPEC ANCHOR SDD SYNC REPORT")
        print("=" * 72)
        for item in items:
            prefix = "[MOD]" if item.item_type == "module" else "[CHG]"
            print(f"{prefix} [{item.sync_state}] {item.item_id}")
            if item.details:
                print(f"      {item.details}")
        if all_missing_map_paths:
            print("-" * 72)
            print(f"Rutas rotas en Mapa de Implementación ({len(all_missing_map_paths)}):")
            for entry in all_missing_map_paths:
                print(f"  - [{entry['module']}] {entry['path']}")
        if all_orphan_anchors:
            print("-" * 72)
            print(f"Anclas @sdd huérfanas [SDD-ORPHAN-ANCHOR] ({len(all_orphan_anchors)}):")
            for anchor in all_orphan_anchors:
                print(
                    f"  - {anchor['file']}:{anchor['line']} -> @sdd {anchor['module']}:{anchor['anchor_id']}"
                )
        if all_unanchored_rules:
            level = "ERROR" if (args.strict or require_all_anchors) else "WARNING"
            print("-" * 72)
            print(
                f"[{level}] Reglas BR-* y contratos CT-* sin ancla @sdd [SDD-UNANCHORED-SPEC] "
                f"({len(all_unanchored_rules)}):"
            )
            for entry in all_unanchored_rules:
                print(
                    f"  - [{entry['module']}] {entry['spec_id']} ({entry['severity']}) -> "
                    f"Añade '// @sdd {entry['spec_id']}' (o '# @sdd {entry['spec_id']}') en {entry['target']}"
                )
        print("=" * 72)
        print(
            f"Módulos: {total_modules} | Cambios activos: {total_changes} | "
            f"Sincronizados: {present_cnt} | Deriva: {diverged_cnt} | "
            f"Rutas rotas: {len(all_missing_map_paths)} | Anclas huérfanas: {len(all_orphan_anchors)} | "
            f"Sin ancla: {len(all_unanchored_rules)} | Pendientes: {pending_cnt}"
        )

    sys.exit(0 if report.is_successful else 1)


if __name__ == "__main__":
    main()
