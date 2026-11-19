---
name: sync-sdd
description: Sensor determinista OpenSpec + Spec Anchor para módulos vivos, Mapa de Implementación, anclas @sdd y tareas en changes/.
---

# Sync SDD (OpenSpec + Spec Anchor)

```bash
python .ai-harness/skills/sync-sdd/runner.py              # auditoría estándar
python .ai-harness/skills/sync-sdd/runner.py --check      # verificación estricta sin mutar sync-state.json
python .ai-harness/skills/sync-sdd/runner.py --strict     # incluye validación heurística de símbolos y tareas abiertas
python .ai-harness/skills/sync-sdd/runner.py --baseline   # registra hashes actuales (spec + target) como línea base
python .ai-harness/skills/sync-sdd/runner.py --tier fast  # auditoría informativa rápida para Fast-Path
python .ai-harness/skills/sync-sdd/runner.py --json       # informe JSON estructurado
```
