"""Runner para la skill app-builder: orquesta la verificación de fases SDD-First, TDD y gates."""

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

CURRENT_DIR = Path(__file__).resolve().parent
HARNESS_DIR = CURRENT_DIR.parent.parent
WORKSPACE_ROOT = HARNESS_DIR.parent
SKILLS_DIR = CURRENT_DIR.parent

if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

from harness_config import load_config, require_dependencies

require_dependencies()


def _run_gate(label: str, cmd: list[str]) -> dict[str, object]:
    res = subprocess.run(
        cmd,
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    return {
        "gate": label,
        "exit_code": res.returncode,
        "passed": res.returncode == 0,
        "output": (res.stdout + ("\n" + res.stderr if res.stderr else "")).strip(),
    }


def _count_living_modules() -> int:
    modules_dir = HARNESS_DIR / "sdd" / "modules"
    if not modules_dir.is_dir():
        return 0
    return sum(
        1
        for p in modules_dir.glob("*.md")
        if p.name not in {"README.md", "INDEX.md"} and not p.name.startswith(".")
    )


def _count_active_changes() -> int:
    changes_dir = HARNESS_DIR / "sdd" / "changes"
    if not changes_dir.is_dir():
        return 0
    return sum(1 for p in changes_dir.iterdir() if p.is_dir() and not p.name.startswith("."))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Skill app-builder: Orquestador SDD-First de construcción end-to-end."
    )
    parser.add_argument(
        "--phase",
        choices=["all", "1", "2", "3", "4"],
        default="all",
        help="Fase cuyas puertas deterministas se verifican.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Muestra el resumen de contexto, módulos SDD y puertas.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra el plan de fases y comandos sin ejecutar los subprocesos.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emite el resultado estructurado en JSON.",
    )
    args = parser.parse_args()

    cfg = load_config(HARNESS_DIR)
    prj = cfg.get("project", {})
    stack = str(prj.get("stack", "generic"))
    test_cmd = str(prj.get("test_command", "") or "")
    strict_sdd = bool(cfg.get("sdd", {}).get("strict_sdd_first", True))

    modules_count = _count_living_modules()
    active_changes = _count_active_changes()

    plan = [
        ("harness-validator", [sys.executable, str(SKILLS_DIR / "harness-validator" / "runner.py"), "--strict"]),
        ("preflight", [sys.executable, str(SKILLS_DIR / "preflight" / "runner.py")]),
        ("sync-sdd", [sys.executable, str(SKILLS_DIR / "sync-sdd" / "runner.py"), "--check", "--strict"]),
    ]

    if args.phase == "1":
        selected = [plan[0], plan[1]]
    elif args.phase in ("2", "3"):
        selected = [plan[1], plan[2]]
    else:
        selected = plan

    gate_results: list[dict[str, object]] = []
    if not args.dry_run:
        for label, cmd in selected:
            gate_results.append(_run_gate(label, cmd))

    all_passed = all(bool(g["passed"]) for g in gate_results) if gate_results else True

    payload = {
        "project": prj.get("name", "<PROYECTO>"),
        "stack": stack,
        "test_command": test_cmd,
        "strict_sdd_first": strict_sdd,
        "living_modules": modules_count,
        "active_changes": active_changes,
        "phase": args.phase,
        "dry_run": args.dry_run,
        "gates": gate_results,
        "is_successful": all_passed,
    }

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print("=" * 72)
        print("SKILL: app-builder — Orquestador SDD-First + Spec Anchor")
        print("=" * 72)
        print(f"Proyecto: {payload['project']} | Stack: {stack} | SDD-First estricto: {strict_sdd}")
        print(f"Módulos vivos (sdd/modules/): {modules_count} | Propuestas activas (sdd/changes/): {active_changes}")
        if args.dry_run:
            print("-" * 72)
            print("[DRY-RUN] Gates planificados:")
            for label, cmd in selected:
                print(f"  - {label}: {' '.join(cmd)}")
        else:
            print("-" * 72)
            for g in gate_results:
                status_tag = "PASSED" if g["passed"] else "FAILED"
                print(f"[{status_tag}] {g['gate']} (exit {g['exit_code']})")
                if not g["passed"] and g["output"]:
                    print(str(g["output"])[:600])
        print("=" * 72)
        print("Protocolo completo: .agents/skills/app-builder/SKILL.md")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
