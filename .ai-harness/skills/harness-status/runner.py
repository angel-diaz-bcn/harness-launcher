"""harness-status: panel unificado de salud del arnés (validador, preflight, sync-sdd y cobertura @sdd)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

current_dir = Path(__file__).resolve().parent
harness_dir = current_dir.parent.parent
workspace_root = harness_dir.parent


def _run_json_skill(script_path: Path, extra_args: list[str]) -> tuple[int, dict]:
    if not script_path.exists():
        return 1, {"error": f"No existe {script_path}"}
    res = subprocess.run(
        [sys.executable, str(script_path), *extra_args, "--json"],
        cwd=workspace_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    try:
        data = json.loads(res.stdout) if res.stdout.strip() else {}
    except json.JSONDecodeError:
        data = {"raw_stdout": res.stdout.strip(), "raw_stderr": res.stderr.strip()}
    return res.returncode, data


def main() -> None:
    parser = argparse.ArgumentParser(description="Panel unificado de salud del arnés")
    parser.add_argument("--json", action="store_true", help="Emitir informe JSON")
    args = parser.parse_args()

    skills_dir = harness_dir / "skills"
    val_code, val_data = _run_json_skill(skills_dir / "harness-validator" / "runner.py", ["--strict"])
    pre_code, pre_data = _run_json_skill(skills_dir / "preflight" / "runner.py", [])
    sync_code, sync_data = _run_json_skill(skills_dir / "sync-sdd" / "runner.py", ["--check"])

    modules_checked = int(sync_data.get("modules_checked", 0))
    drift_modules = sync_data.get("drift_modules", [])
    orphan_anchors = sync_data.get("orphan_anchors", [])
    unanchored_rules = sync_data.get("unanchored_rules", [])
    missing_map_paths = sync_data.get("missing_map_paths", [])
    missing_test_paths = sync_data.get("missing_test_paths", [])
    uncovered_dirs = sync_data.get("uncovered_source_dirs", [])
    pending_changes = sync_data.get("pending_changes", [])

    is_healthy = (val_code == 0) and (pre_code == 0) and (sync_code == 0)

    next_actions: list[str] = []
    if val_code != 0:
        next_actions.append("Corregir violaciones en harness-validator (--strict).")
    if pre_code != 0:
        next_actions.append("Resolver incidencias de preflight (tests, arquitectura, contratos o tokens).")
    if drift_modules:
        next_actions.append(
            f"Sincronizar deriva en {', '.join(drift_modules)} (consolidate-change / actualizar spec / sync-sdd --baseline)."
        )
    if orphan_anchors:
        next_actions.append(f"Eliminar o actualizar {len(orphan_anchors)} ancla(s) @sdd huérfana(s).")
    if unanchored_rules:
        next_actions.append(f"Añadir anclas @sdd en código para {len(unanchored_rules)} regla(s)/contrato(s) pendiente(s).")
    if missing_map_paths or missing_test_paths:
        next_actions.append("Corregir rutas o tests ausentes en Mapa de Implementación.")
    if uncovered_dirs:
        next_actions.append(f"Crear módulos SDD para carpetas sin cobertura: {', '.join(uncovered_dirs)}.")
    if pending_changes:
        next_actions.append(f"Completar o consolidar {len(pending_changes)} propuesta(s) activa(s) en changes/.")
    if not next_actions:
        next_actions.append("Todo limpio. Listo para desarrollar o publicar con /git-publish.")

    summary = {
        "healthy": is_healthy,
        "gates": {
            "harness_validator": {"exit_code": val_code, "status": val_data.get("overall_status", "UNKNOWN")},
            "preflight": {"exit_code": pre_code, "is_successful": pre_data.get("is_successful", pre_code == 0)},
            "sync_sdd": {"exit_code": sync_code, "is_successful": sync_data.get("is_successful", sync_code == 0)},
        },
        "sdd_metrics": {
            "modules_checked": modules_checked,
            "drift_modules": drift_modules,
            "orphan_anchors_count": len(orphan_anchors),
            "unanchored_rules_count": len(unanchored_rules),
            "missing_map_paths_count": len(missing_map_paths),
            "missing_test_paths_count": len(missing_test_paths),
            "uncovered_source_dirs": uncovered_dirs,
            "pending_changes_count": len(pending_changes),
        },
        "next_actions": next_actions,
    }

    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        badge = "SALUDABLE (100% VERDE)" if is_healthy else "REQUIERE ATENCIÓN"
        print("HARNESS STATUS DASHBOARD")
        print("=" * 72)
        print(f"Estado global:       {badge}")
        print(f"harness-validator:   {'PASSED' if val_code == 0 else 'FAILED'} (exit {val_code})")
        print(f"preflight:           {'PASSED' if pre_code == 0 else 'FAILED'} (exit {pre_code})")
        print(f"sync-sdd --check:    {'PASSED' if sync_code == 0 else 'FAILED'} (exit {sync_code})")
        print("-" * 72)
        print(
            f"Módulos SDD: {modules_checked} | Deriva: {len(drift_modules)} | "
            f"Rutas/Tests rotos: {len(missing_map_paths) + len(missing_test_paths)} | "
            f"Anclas huérfanas: {len(orphan_anchors)} | Sin ancla: {len(unanchored_rules)}"
        )
        print(f"Carpetas sin módulo: {len(uncovered_dirs)} | Cambios activos pendientes: {len(pending_changes)}")
        print("-" * 72)
        print("Siguientes pasos recomendados:")
        for action in next_actions:
            print(f"  - {action}")
        print("=" * 72)

    sys.exit(0 if is_healthy else 1)


if __name__ == "__main__":
    main()
