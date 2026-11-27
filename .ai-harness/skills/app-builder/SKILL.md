---
name: app-builder
description: Construye la aplicación end-to-end sobre el chasis del arnés siguiendo SDD-First, OpenSpec + Spec Anchor (@sdd), TDD y puertas deterministas multi-stack.
---

# App Builder Skill

Orquestador de construcción end-to-end sobre el chasis configurado por `bootstrap-harness`.

## Comandos

```bash
python .ai-harness/skills/app-builder/runner.py                 # verifica las 4 fases (validator + preflight + sync-sdd --check --strict)
python .ai-harness/skills/app-builder/runner.py --phase 1       # verifica contratos y estructura antes de codificar
python .ai-harness/skills/app-builder/runner.py --status        # resumen de módulos SDD, propuestas y gates
python .ai-harness/skills/app-builder/runner.py --dry-run       # muestra el plan sin ejecutar subprocesos
python .ai-harness/skills/app-builder/runner.py --json          # salida JSON estructurada
```

Ver protocolo completo en `.agents/skills/app-builder/SKILL.md`.
