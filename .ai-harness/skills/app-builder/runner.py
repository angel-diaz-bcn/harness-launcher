"""Runner para la skill app-builder: orquesta la verificación y guía de construcción."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
HARNESS_DIR = CURRENT_DIR.parent.parent
WORKSPACE_ROOT = HARNESS_DIR.parent

SKILLS_DIR = CURRENT_DIR.parent
if str(SKILLS_DIR) not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR))

try:
    from harness_config import harness_dir_of
except ImportError:
    pass


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Skill app-builder: Orquesta la construcción end-to-end con guardrails."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula la verificación sin aplicar modificaciones.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Muestra el estado actual de los requisitos y gates de construcción.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    print("=" * 60)
    print("SKILL: app-builder — Orquestador de Construcción End-to-End")
    print("=" * 60)
    print("Directorio de especificaciones (input): .ai-harness/input/")
    print("Gobernanza activa: Validación obligatoria de contratos, TDD y 2 Gates.")
    print("-" * 60)
    print("[INFO] Esta skill define el protocolo de construcción guiada para Agentes de IA.")
    print("[INFO] Consulta .agents/skills/app-builder/SKILL.md para ver las fases:")
    print("  - Fase 1: Verificación de Contratos y Guardrails")
    print("  - Fase 2: Núcleo Lógico y Pruebas Unitarias (GATE 1: tests 100%)")
    print("  - Fase 3: Interfaz de Usuario y Conversión")
    print("  - Fase 4: Verificación Integral y Cierre (GATE 2: build & preflight)")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())

