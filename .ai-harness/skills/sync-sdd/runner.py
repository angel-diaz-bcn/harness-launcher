"""sync-sdd: auditor bidireccional determinista OpenSpec + Spec Anchor (spec <-> código)."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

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

from models import (
    DriftModuleItem,
    MissingMapPathItem,
    MissingSymbolItem,
    OrphanAnchorItem,
    PendingChangeItem,
    SddSyncItem,
    SddSyncReport,
    UnanchoredRuleItem,
)

STATE_PATH = harness_dir / "memory" / "sync-state.json"

IGNORED_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    "build",
    "dist",
    ".dart_tool",
    ".venv",
    "venv",
    ".pytest_cache",
    ".mypy_cache",
}

BINARY_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".pdf",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".eot",
    ".zip",
    ".tar",
    ".gz",
    ".pyc",
    ".pyo",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
}

ANCHOR_PATTERN = re.compile(
    r"(?://|#)\s*@sdd\s+([A-Za-z0-9_.:-]+(?:\s*,\s*[A-Za-z0-9_.:-]+)*)"
)
CODE_BLOCK_PATTERN = re.compile(r"```.*?```", re.DOTALL)
CT_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:#{2,4}\s+|-\s+\*{0,2})(CT-[A-Z0-9_-]*\d+)\b"
)
BR_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:#{2,4}\s+|-\s+\*{0,2})(BR-[A-Z0-9_-]*\d+)\b([^\n]*)"
)


def _normalize_text(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    without_accents = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", without_accents).lower().strip()


def _value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip("\"'")


def _is_ignored(path: Path, base: Path) -> bool:
    try:
        rel_parts = path.relative_to(base).parts
    except ValueError:
        rel_parts = path.parts
    return any(part in IGNORED_DIRS for part in rel_parts)


def _iter_source_files(target_path: Path) -> list[Path]:
    if not target_path.exists():
        return []
    if target_path.is_file():
        return [target_path]
    files: list[Path] = []
    for p in target_path.rglob("*"):
        if p.is_file() and not _is_ignored(p, target_path):
            files.append(p)
    files.sort(key=lambda item: item.relative_to(target_path).as_posix())
    return files


def _hash_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _hash_target(target_path: Path | None) -> str:
    if target_path is None or not target_path.exists():
        return ""
    if target_path.is_file():
        return _hash_file(target_path)
    hasher = hashlib.sha256()
    for file_path in _iter_source_files(target_path):
        rel = file_path.relative_to(target_path).as_posix().encode("utf-8")
        hasher.update(rel)
        hasher.update(b"\0")
        hasher.update(file_path.read_bytes())
        hasher.update(b"\0")
    return hasher.hexdigest()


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


def _is_placeholder(val: str) -> bool:
    clean = val.strip()
    if not clean or clean in {"-", "—", "N/A", "n/a"}:
        return True
    if "..." in clean or "[" in clean or "<" in clean:
        return True
    return False


def _parse_implementation_map(content: str, map_heading: str) -> list[tuple[str, str, str]]:
    """Extrae filas (contrato_o_flujo, simbolo, ruta_disco) de la tabla del Mapa de Implementación."""
    norm_heading = _normalize_text(map_heading)
    lines = content.splitlines()
    in_section = False
    rows: list[tuple[str, str, str]] = []

    for line in lines:
        stripped = line.strip()
        heading_match = re.match(r"^#{1,6}\s+(?:\d+\.\s*)?(.+)$", stripped)
        if heading_match:
            heading_text = _normalize_text(heading_match.group(1))
            if norm_heading in heading_text:
                in_section = True
                continue
            elif in_section and stripped.startswith("## "):
                break

        if not in_section or not stripped.startswith("|"):
            continue

        parts = [p.strip().strip("`") for p in stripped.strip("|").split("|")]
        if len(parts) < 3:
            continue
        # Saltar cabecera y separador
        if all(set(p) <= {"-", ":", " "} for p in parts):
            continue
        if _normalize_text(parts[0]) in {"contrato / flujo", "contrato", "flujo"}:
            continue

        contract_or_flow = parts[0]
        symbol = parts[1]
        disk_path = parts[2]
        rows.append((contract_or_flow, symbol, disk_path))

    return rows


def _extract_spec_items(content: str) -> dict[str, str]:
    """Extrae contratos CT-* y reglas BR-* fuera de bloques de código: {id: severity}."""
    stripped_content = CODE_BLOCK_PATTERN.sub("", content)
    items: dict[str, str] = {}

    for match in CT_PATTERN.finditer(stripped_content):
        ct_id = match.group(1).strip()
        items.setdefault(ct_id, "CONTRACT")

    for match in BR_PATTERN.finditer(stripped_content):
        br_id = match.group(1).strip()
        rest = match.group(2).upper()
        if "[CRITICAL]" in rest:
            sev = "CRITICAL"
        elif "[WARNING]" in rest:
            sev = "WARNING"
        elif "[INFO]" in rest:
            sev = "INFO"
        else:
            sev = "INFO"
        items.setdefault(br_id, sev)

    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenSpec + Spec Anchor SDD sync auditor")
    parser.add_argument("--json", action="store_true", help="Emitir informe JSON")
    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Registrar hashes actuales de módulos y código como línea base",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Auditar sin modificar sync-state.json; falla ante cualquier deriva o ancla huérfana",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Modo estricto: falla ante reglas sin ancla, símbolos ausentes y tareas abiertas",
    )
    parser.add_argument(
        "--tier",
        choices=["fast", "standard", "core"],
        default="standard",
        help="Nivel de rigurosidad del cambio",
    )
    args = parser.parse_args()

    try:
        config = load_config(workspace_root)
    except FileNotFoundError:
        config = {}

    sdd_cfg = config.get("sdd", {}) if isinstance(config, dict) else {}
    map_heading = str(sdd_cfg.get("implementation_map_heading", "Mapa de implementación"))
    require_all_anchors = bool(sdd_cfg.get("require_all_anchors", False))

    sdd_dir = harness_dir / "sdd"
    modules_dir = sdd_dir / "modules"
    changes_dir = sdd_dir / "changes"

    previous_state = _load_state()
    next_state = {"version": 2, "modules": dict(previous_state.get("modules", {}))}

    items: list[SddSyncItem] = []
    drift_modules: list[DriftModuleItem] = []
    missing_map_paths: list[MissingMapPathItem] = []
    missing_symbols: list[MissingSymbolItem] = []
    orphan_anchors: list[OrphanAnchorItem] = []
    unanchored_rules: list[UnanchoredRuleItem] = []
    pending_changes: list[PendingChangeItem] = []

    module_specs: dict[str, dict[str, str]] = {}
    module_targets: list[tuple[str, str, Path | None, str]] = []

    # 1. Auditar Módulos Vivos en modules/ (Hashes + Mapa de Implementación)
    if modules_dir.is_dir():
        for mod_path in sorted(modules_dir.glob("*.md")):
            if mod_path.name in {"README.md", "INDEX.md"} or mod_path.name.startswith("."):
                continue

            content = mod_path.read_text(encoding="utf-8", errors="ignore")
            mod_id = _value(content, "module_id") or f"MOD-{mod_path.stem}"
            target_str = _value(content, "target_path") or ""
            version = _value(content, "version") or "1.0.0"

            target_path = workspace_root / target_str if target_str else None
            has_target = target_path.exists() if target_path else False

            mod_hash = _hash_file(mod_path)
            target_hash = _hash_target(target_path) if has_target else ""
            prev = previous_state.get("modules", {}).get(mod_id)

            rel_mod_path = str(mod_path.relative_to(workspace_root)).replace("\\", "/")

            if not target_str:
                state = "N/A"
                details = "Módulo sin target_path declarado"
            elif not has_target:
                state = "MISSING"
                details = f"El target '{target_str}' no existe en disco"
                drift_modules.append(
                    DriftModuleItem(
                        module_id=mod_id,
                        path=rel_mod_path,
                        reason="target_missing",
                    )
                )
            elif args.baseline:
                state = "PRESENT"
                details = "Línea base registrada (spec + código)"
            elif prev is None:
                state = "PRESENT"
                details = "Target existe sin línea base previa (ejecutar --baseline)"
            else:
                spec_changed = prev.get("mod_hash") != mod_hash
                code_changed = bool(prev.get("target_hash")) and prev.get("target_hash") != target_hash
                if spec_changed and code_changed:
                    state = "DIVERGED"
                    details = "Han cambiado tanto la spec como el código desde la última línea base"
                    drift_modules.append(
                        DriftModuleItem(module_id=mod_id, path=rel_mod_path, reason="both_changed")
                    )
                elif spec_changed:
                    state = "DIVERGED"
                    details = "El módulo (spec) ha cambiado desde la última línea base"
                    drift_modules.append(
                        DriftModuleItem(module_id=mod_id, path=rel_mod_path, reason="spec_changed")
                    )
                elif code_changed:
                    state = "DIVERGED"
                    details = "El código en target_path ha cambiado desde la última línea base"
                    drift_modules.append(
                        DriftModuleItem(module_id=mod_id, path=rel_mod_path, reason="code_changed")
                    )
                else:
                    state = "PRESENT"
                    details = "Módulo sincronizado con código y línea base"

            if args.baseline or (not args.check and state == "PRESENT"):
                next_state["modules"][mod_id] = {
                    "mod_hash": mod_hash,
                    "target_hash": target_hash,
                    "version": version,
                    "recorded_at": datetime.now(timezone.utc).isoformat(),
                }

            # Validar Mapa de Implementación
            for contract_or_flow, symbol, disk_path in _parse_implementation_map(content, map_heading):
                if _is_placeholder(disk_path):
                    continue
                resolved_disk = workspace_root / disk_path
                if not resolved_disk.exists():
                    missing_map_paths.append(
                        MissingMapPathItem(
                            module_id=mod_id,
                            contract_or_flow=contract_or_flow,
                            disk_path=disk_path,
                        )
                    )
                elif args.strict and not _is_placeholder(symbol):
                    clean_sym = symbol.split("::")[-1].strip()
                    if clean_sym:
                        file_text = resolved_disk.read_text(encoding="utf-8", errors="ignore")
                        if not re.search(rf"\b{re.escape(clean_sym)}\b", file_text):
                            missing_symbols.append(
                                MissingSymbolItem(
                                    module_id=mod_id,
                                    symbol=clean_sym,
                                    disk_path=disk_path,
                                )
                            )

            spec_items = _extract_spec_items(content)
            module_specs[mod_id] = spec_items
            module_targets.append((mod_id, target_str, target_path, rel_mod_path))

            items.append(
                SddSyncItem(
                    item_type="module",
                    item_id=mod_id,
                    path=rel_mod_path,
                    target=target_str,
                    status="ACTIVE",
                    sync_state=state,
                    details=details,
                )
            )

    # 2. Auditoría Bidireccional de Anclas @sdd (Código <-> Spec)
    anchored_pairs: set[tuple[str, str]] = set()
    seen_orphans: set[tuple[str, str, int]] = set()

    for mod_id, _target_str, target_path, _rel_mod in module_targets:
        if target_path is None or not target_path.exists():
            continue
        for src_file in _iter_source_files(target_path):
            if src_file.suffix.lower() in BINARY_EXTENSIONS:
                continue
            rel_src = str(src_file.relative_to(workspace_root)).replace("\\", "/")
            try:
                lines = src_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue

            for idx, line in enumerate(lines, start=1):
                for m_anchor in ANCHOR_PATTERN.finditer(line):
                    raw_tokens = [t.strip() for t in m_anchor.group(1).split(",") if t.strip()]
                    for token in raw_tokens:
                        if ":" in token:
                            ref_mod, ref_id = token.split(":", 1)
                            target_mod = ref_mod.strip()
                            target_rule = ref_id.strip()
                        else:
                            target_mod = mod_id
                            target_rule = token

                        valid_target = (
                            target_mod in module_specs
                            and target_rule in module_specs[target_mod]
                        )
                        if valid_target:
                            anchored_pairs.add((target_mod, target_rule))
                        else:
                            orphan_key = (rel_src, token, idx)
                            if orphan_key not in seen_orphans:
                                seen_orphans.add(orphan_key)
                                orphan_anchors.append(
                                    OrphanAnchorItem(
                                        module_id=target_mod,
                                        anchor=token,
                                        file_path=rel_src,
                                        line=idx,
                                    )
                                )

    for mod_id, _target_str, target_path, _rel_mod in module_targets:
        if target_path is None or not target_path.exists():
            continue
        for spec_item_id, severity in module_specs.get(mod_id, {}).items():
            if (mod_id, spec_item_id) not in anchored_pairs:
                unanchored_rules.append(
                    UnanchoredRuleItem(
                        module_id=mod_id,
                        target_id=spec_item_id,
                        severity=severity,
                    )
                )

    # 3. Auditar Cambios Activos en changes/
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
                    PendingChangeItem(
                        change_id=change_dir.name,
                        status=status,
                        pending_tasks=pending,
                        completed_tasks=completed,
                    )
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
                    path=str(change_dir.relative_to(workspace_root)).replace("\\", "/"),
                    status=status,
                    sync_state=state,
                    details=details,
                    pending_tasks=pending,
                    completed_tasks=completed,
                )
            )

    if not args.check and (args.baseline or next_state["modules"] != previous_state.get("modules", {})):
        _save_state(next_state)

    total_modules = sum(1 for i in items if i.item_type == "module")
    total_changes = sum(1 for i in items if i.item_type == "change")
    present_cnt = sum(1 for i in items if i.sync_state == "PRESENT")
    pending_cnt = sum(1 for i in items if i.sync_state == "PENDING_TASKS")
    diverged_cnt = sum(1 for i in items if i.sync_state == "DIVERGED")
    missing_cnt = sum(1 for i in items if i.sync_state == "MISSING")

    drift_detected = bool(drift_modules) or diverged_cnt > 0 or missing_cnt > 0

    is_success = True
    if orphan_anchors or missing_map_paths:
        is_success = False
    if args.strict and missing_symbols:
        is_success = False
    if (args.check or args.strict or args.tier != "fast") and drift_detected:
        is_success = False
    if (args.strict or require_all_anchors) and unanchored_rules:
        is_success = False
    if args.strict and pending_changes:
        is_success = False
    elif args.tier != "fast" and any(c.status == "IMPLEMENTING" for c in pending_changes):
        is_success = False

    report = SddSyncReport(
        modules_checked=total_modules,
        total_modules=total_modules,
        total_changes=total_changes,
        present=present_cnt,
        pending=pending_cnt,
        diverged=diverged_cnt,
        drift_detected=drift_detected,
        drift_modules=drift_modules,
        missing_map_paths=missing_map_paths,
        missing_symbols=missing_symbols,
        orphan_anchors=orphan_anchors,
        unanchored_rules=unanchored_rules,
        pending_changes=pending_changes,
        items=items,
        is_successful=is_success,
    )

    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        print("OPENSPEC + SPEC ANCHOR (SDD) SYNC REPORT")
        print("=" * 72)
        for item in items:
            prefix = "[MOD]" if item.item_type == "module" else "[CHG]"
            print(f"{prefix} [{item.sync_state}] {item.item_id}")
            if item.details:
                print(f"      {item.details}")
        if missing_map_paths:
            print("-" * 72)
            for mp in missing_map_paths:
                print(f"[ERROR] [SDD-MAP-MISSING] {mp.module_id} ({mp.contract_or_flow}): no existe '{mp.disk_path}'")
        if missing_symbols:
            print("-" * 72)
            for ms in missing_symbols:
                print(f"[ERROR] [SDD-SYMBOL-MISSING] {ms.module_id}: símbolo '{ms.symbol}' no encontrado en '{ms.disk_path}'")
        if orphan_anchors:
            print("-" * 72)
            for oa in orphan_anchors:
                print(f"[ERROR] [SDD-ORPHAN-ANCHOR] {oa.file_path}:{oa.line} -> @sdd {oa.anchor} (no existe en {oa.module_id})")
        if unanchored_rules:
            print("-" * 72)
            level = "ERROR" if (args.strict or require_all_anchors) else "WARNING"
            for ur in unanchored_rules:
                print(f"[{level}] [SDD-UNANCHORED-SPEC] {ur.module_id}:{ur.target_id} [{ur.severity}] sin ancla @sdd en código")
        print("=" * 72)
        print(
            f"Módulos: {total_modules} | Cambios: {total_changes} | "
            f"Sincronizados: {present_cnt} | Deriva: {len(drift_modules)} | "
            f"Rutas rotas: {len(missing_map_paths)} | Huérfanas: {len(orphan_anchors)} | "
            f"Sin ancla: {len(unanchored_rules)}"
        )

    sys.exit(0 if report.is_successful else 1)


if __name__ == "__main__":
    main()
