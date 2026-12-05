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
    match = re.search(rf"^{re.escape(key)}:[ \t]*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    raw = re.sub(r"\s+#.*$", "", match.group(1)).strip()
    return raw.strip("\"'")


def _extract_target_paths(content: str) -> list[str]:
    """Extrae target_paths (lista YAML) y/o target_path (único) de la cabecera del módulo."""
    paths: list[str] = []

    # 1. Buscar bloque YAML target_paths:
    block_match = re.search(r"^target_paths:[ \t]*(.*)$", content, re.MULTILINE)
    if block_match:
        inline = block_match.group(1).strip()
        if inline.startswith("[") and inline.endswith("]"):
            for part in inline[1:-1].split(","):
                clean = part.strip().strip("\"'")
                if clean and clean not in paths:
                    paths.append(clean)
        else:
            rest = content[block_match.end():].splitlines()
            for line in rest[1:] if rest and rest[0] == "" else rest:
                m_item = re.match(r"^\s+-\s+(.+)$", line)
                if m_item:
                    clean = m_item.group(1).strip().strip("\"'")
                    if clean and clean not in paths:
                        paths.append(clean)
                elif line.strip():
                    break

    # 2. Fallback / complemento con target_path único
    single = _value(content, "target_path")
    if single and single not in paths:
        paths.append(single)

    return paths


def _hash_targets(paths: list[Path]) -> str:
    """Calcula un hash determinista combinado para uno o varios targets (archivos o directorios)."""
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda p: p.as_posix()):
        rel = path.relative_to(workspace_root).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(b"\0")
        digest.update(_hash_target(path).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()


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


def _parse_implementation_map(content: str, map_heading: str) -> list[tuple[str, str, str]]:
    """Extrae tuplas (simbolo, ruta_en_disco, ruta_test) de la tabla bajo Mapa de Implementación."""
    heading_pattern = re.compile(
        rf"^#{{1,6}}\s+(?:\d+\.\s*)?{re.escape(map_heading)}\s*$",
        re.IGNORECASE | re.MULTILINE,
    )
    match = heading_pattern.search(content)
    if not match:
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
    test_idx = next((i for i, h in enumerate(header) if "prueba" in h or "test" in h or "verificaci" in h), 3)

    entries: list[tuple[str, str, str]] = []
    for row in rows[1:]:
        if len(row) <= path_idx:
            continue
        raw_path = row[path_idx].strip()
        raw_sym = row[sym_idx].strip() if len(row) > sym_idx else ""
        raw_test = row[test_idx].strip() if len(row) > test_idx else ""
        if _is_placeholder_cell(raw_path):
            continue
        clean_test = "" if _is_placeholder_cell(raw_test) else raw_test
        entries.append((raw_sym, raw_path, clean_test))
    return entries


def _detect_anchor_stuffing(anchors: list[dict[str, str]]) -> list[dict[str, str]]:
    """Detecta archivos donde >=3 anclas @sdd están apiladas en cabecera o líneas consecutivas."""
    by_file: dict[str, list[int]] = {}
    for a in anchors:
        by_file.setdefault(a["file"], []).append(int(a["line"]))

    warnings: list[dict[str, str]] = []
    for rel_file, lines in sorted(by_file.items()):
        unique_lines = sorted(set(lines))
        if len(unique_lines) < 3:
            continue
        in_header = all(ln <= 15 for ln in unique_lines)
        consecutive_run = 1
        max_run = 1
        for i in range(1, len(unique_lines)):
            if unique_lines[i] <= unique_lines[i - 1] + 1:
                consecutive_run += 1
                max_run = max(max_run, consecutive_run)
            else:
                consecutive_run = 1
        if in_header or max_run >= 3:
            warnings.append(
                {
                    "rule_id": "SDD-ANCHOR-STUFFING",
                    "file": rel_file,
                    "count": str(len(unique_lines)),
                    "reason": "apiladas en cabecera" if in_header else "apiladas en líneas consecutivas",
                }
            )
    return warnings


def _find_uncovered_source_dirs(raw_modules: list[dict]) -> list[str]:
    """Detecta directorios de primer nivel en src/ o lib/ sin módulo en modules/."""
    if not raw_modules:
        return []
    declared_targets = [
        Path(t.rstrip("/")).as_posix()
        for m in raw_modules
        for t in m.get("target_strs", [])
    ]
    uncovered: list[str] = []
    for root_name in ("src", "lib"):
        root_dir = workspace_root / root_name
        if not root_dir.is_dir():
            continue
        for child in sorted(root_dir.iterdir()):
            if not child.is_dir() or child.name.startswith((".", "_")) or child.name in IGNORED_DIRS:
                continue
            rel = child.relative_to(workspace_root).as_posix()
            is_covered = any(
                rel == t or rel.startswith(f"{t}/") or t.startswith(f"{rel}/")
                for t in declared_targets
            )
            if not is_covered:
                uncovered.append(rel)
    return uncovered


def _find_uncovered_source_files(raw_modules: list[dict]) -> list[str]:
    """Audita Código -> Spec: detecta archivos fuente en src/, lib/ o scripts/ fuera de todo MOD-*."""
    if not raw_modules:
        return []
    declared_targets = [
        Path(t.rstrip("/")).as_posix()
        for m in raw_modules
        for t in m.get("target_strs", [])
    ]
    uncovered: list[str] = []
    for root_name in ("src", "lib", "scripts"):
        root_dir = workspace_root / root_name
        if not root_dir.is_dir():
            continue
        for item in sorted(root_dir.rglob("*")):
            if any(part in IGNORED_DIRS for part in item.parts):
                continue
            if not item.is_file() or item.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            rel = item.relative_to(workspace_root).as_posix()
            if any(rel == t or rel.startswith(f"{t}/") for t in declared_targets):
                continue
            uncovered.append(rel)
    return uncovered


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
            target_strs = _extract_target_paths(content)
            target_str = ", ".join(target_strs)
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
                    "target_strs": target_strs,
                    "version": version,
                    "spec_rules": spec_rules,
                }
            )

    items: list[SddSyncItem] = []
    drift_modules: list[str] = []
    all_missing_map_paths: list[dict[str, str]] = []
    all_missing_test_paths: list[dict[str, str]] = []
    all_directory_map_paths: list[dict[str, str]] = []
    all_missing_symbols: list[dict[str, str]] = []
    all_orphan_anchors: list[dict[str, str]] = []
    all_unanchored_rules: list[dict[str, str]] = []
    all_anchor_stuffing: list[dict[str, str]] = []
    seen_anchors: set[tuple[str, str, str, str]] = set()
    anchored_ids_by_module: dict[str, set[str]] = {}
    scanned_anchors_by_mod: dict[str, list[dict[str, str]]] = {}

    # Pre-escaneo de anclas @sdd en todos los target_paths para soportar anclas cruzadas MOD-x:BR-y
    for mod in raw_modules:
        mod_id = mod["mod_id"]
        anchors: list[dict[str, str]] = []
        for t_str in mod["target_strs"]:
            t_path = workspace_root / t_str
            if t_path.exists():
                anchors.extend(_scan_sdd_anchors(t_path, mod_id))
        scanned_anchors_by_mod[mod_id] = anchors
        for anchor in anchors:
            anchored_ids_by_module.setdefault(anchor["module"], set()).add(anchor["anchor_id"])

    # Paso 2: Auditar cada módulo vivo
    for mod in raw_modules:
        mod_path: Path = mod["path"]
        content: str = mod["content"]
        mod_id: str = mod["mod_id"]
        target_str: str = mod["target_str"]
        target_strs: list[str] = mod["target_strs"]
        version: str = mod["version"]

        target_paths = [workspace_root / t for t in target_strs]
        existing_targets = [p for p in target_paths if p.exists()]
        missing_targets = [t for t, p in zip(target_strs, target_paths) if not p.exists()]
        has_target = len(target_strs) > 0 and len(missing_targets) == 0

        mod_hash = _hash_file(mod_path)
        target_hash = _hash_targets(existing_targets) if existing_targets else ""
        prev = previous_state.get("modules", {}).get(mod_id)

        # 2a. Validar rutas, tests y símbolos del Mapa de Implementación
        mod_missing_paths: list[str] = []
        mod_missing_tests: list[str] = []
        mod_dir_paths: list[str] = []
        mod_missing_symbols: list[str] = []
        for sym, rel_disk_path, rel_test_path in _parse_implementation_map(content, map_heading):
            disk_file = workspace_root / rel_disk_path
            if not disk_file.exists():
                mod_missing_paths.append(rel_disk_path)
                all_missing_map_paths.append({"module": mod_id, "path": rel_disk_path})
            elif disk_file.is_dir():
                mod_dir_paths.append(rel_disk_path)
                all_directory_map_paths.append({"module": mod_id, "path": rel_disk_path})
            elif args.strict and sym and not _is_placeholder_cell(sym):
                clean_sym = sym.split("::")[-1].strip()
                if clean_sym:
                    file_text = disk_file.read_text(encoding="utf-8", errors="ignore")
                    if clean_sym not in file_text:
                        mod_missing_symbols.append(f"{rel_disk_path}::{clean_sym}")
                        all_missing_symbols.append(
                            {"module": mod_id, "path": rel_disk_path, "symbol": clean_sym}
                        )

            if rel_test_path:
                test_file = workspace_root / rel_test_path
                if not test_file.exists():
                    mod_missing_tests.append(rel_test_path)
                    all_missing_test_paths.append({"module": mod_id, "path": rel_test_path})

        # 2b. Auditar anclas semánticas @sdd en target_paths (huérfanas, stuffing y sin ancla)
        mod_orphans: list[dict[str, str]] = []
        mod_stuffing_msgs: list[str] = []
        if existing_targets:
            mod_scanned = scanned_anchors_by_mod.get(mod_id, [])
            for w in _detect_anchor_stuffing(mod_scanned):
                mod_stuffing_msgs.append(f"{w['file']} ({w['count']} anclas {w['reason']})")
                all_anchor_stuffing.append({**w, "module": mod_id})
            for anchor in mod_scanned:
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
        if existing_targets:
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
            details = f"Target(s) no encontrados en disco: {', '.join(missing_targets)}"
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
        if mod_missing_tests:
            details += f" | Tests ausentes en Mapa de Implementación: {', '.join(mod_missing_tests)}"
        if mod_dir_paths:
            details += f" | Rutas en Mapa apuntan a directorio (usar archivo): {', '.join(mod_dir_paths)}"
        if mod_orphans:
            orphan_ids = ", ".join(f"{o['anchor_id']} ({o['file']}:{o['line']})" for o in mod_orphans)
            details += f" | Anclas @sdd huérfanas [SDD-ORPHAN-ANCHOR]: {orphan_ids}"
        if mod_stuffing_msgs:
            details += f" | Anchor stuffing [SDD-ANCHOR-STUFFING]: {'; '.join(mod_stuffing_msgs)}"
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
                missing_test_paths=mod_missing_tests,
                directory_map_paths=mod_dir_paths,
                missing_symbols=mod_missing_symbols,
                orphan_anchors=mod_orphans,
                unanchored_rules=mod_unanchored_rules,
                anchor_stuffing_warnings=mod_stuffing_msgs,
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

    uncovered_source_dirs = _find_uncovered_source_dirs(raw_modules)
    uncovered_source_files = _find_uncovered_source_files(raw_modules)

    # Criterio de éxito
    is_fast_info = args.tier == "fast" and not args.check and not args.strict
    if is_fast_info:
        is_success = True
    else:
        has_hash_drift = diverged_cnt > 0 or missing_cnt > 0
        has_map_errors = (
            len(all_missing_map_paths) > 0
            or len(all_missing_test_paths) > 0
            or (args.strict and (len(all_missing_symbols) > 0 or len(all_directory_map_paths) > 0))
        )
        has_orphans = len(all_orphan_anchors) > 0
        has_unanchored_specs = (args.strict or require_all_anchors) and len(all_unanchored_rules) > 0
        has_uncovered_code = args.strict and len(uncovered_source_files) > 0
        has_blocking_tasks = (
            any(i.sync_state == "PENDING_TASKS" and (args.strict or i.status == "IMPLEMENTING") for i in items)
        )
        has_unconsolidated = (
            args.strict and any(i.sync_state == "READY_TO_CONSOLIDATE" for i in items)
        )
        is_success = not (
            has_hash_drift
            or has_map_errors
            or has_orphans
            or has_unanchored_specs
            or has_uncovered_code
            or has_blocking_tasks
            or has_unconsolidated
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
        missing_test_paths=all_missing_test_paths,
        directory_map_paths=all_directory_map_paths,
        missing_symbols=all_missing_symbols,
        orphan_anchors=all_orphan_anchors,
        unanchored_rules=all_unanchored_rules,
        anchor_stuffing_warnings=all_anchor_stuffing,
        uncovered_source_dirs=uncovered_source_dirs,
        uncovered_source_files=uncovered_source_files,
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
        if all_missing_test_paths:
            print("-" * 72)
            print(f"Tests ausentes en Mapa de Implementación ({len(all_missing_test_paths)}):")
            for entry in all_missing_test_paths:
                print(f"  - [{entry['module']}] {entry['path']}")
        if all_orphan_anchors:
            print("-" * 72)
            print(f"Anclas @sdd huérfanas [SDD-ORPHAN-ANCHOR] ({len(all_orphan_anchors)}):")
            for anchor in all_orphan_anchors:
                print(
                    f"  - {anchor['file']}:{anchor['line']} -> @sdd {anchor['module']}:{anchor['anchor_id']}"
                )
        if all_anchor_stuffing:
            print("-" * 72)
            print(f"[WARNING] Posible anchor stuffing [SDD-ANCHOR-STUFFING] ({len(all_anchor_stuffing)}):")
            for w in all_anchor_stuffing:
                print(f"  - [{w['module']}] {w['file']} ({w['count']} anclas {w['reason']})")
        if uncovered_source_dirs:
            print("-" * 72)
            print(f"[WARNING] Carpetas de código sin módulo SDD asignado ({len(uncovered_source_dirs)}):")
            for d in uncovered_source_dirs:
                print(f"  - {d}/")
        if uncovered_source_files:
            level = "ERROR" if args.strict else "WARNING"
            print("-" * 72)
            print(f"[{level}] Archivos fuente huérfanos (Código -> Spec) sin módulo MOD-* ({len(uncovered_source_files)}):")
            for f in uncovered_source_files[:20]:
                print(f"  - {f}")
            if len(uncovered_source_files) > 20:
                print(f"  ... y {len(uncovered_source_files) - 20} más")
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
            f"Rutas rotas: {len(all_missing_map_paths)} | Tests rotos: {len(all_missing_test_paths)} | "
            f"Anclas huérfanas: {len(all_orphan_anchors)} | Sin ancla: {len(all_unanchored_rules)} | "
            f"Pendientes: {pending_cnt}"
        )

    sys.exit(0 if report.is_successful else 1)


if __name__ == "__main__":
    main()
