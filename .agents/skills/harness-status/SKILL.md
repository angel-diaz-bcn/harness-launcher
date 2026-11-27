---
name: harness-status
description: Panel unificado de salud del arnés que resume harness-validator, preflight, sync-sdd, cobertura @sdd y próximos pasos.
---

# Harness Status

Ejecuta en una sola llamada las tres puertas del arnés (`harness-validator --strict`, `preflight` y `sync-sdd --check`) y presenta un resumen accionable con métricas SDD y próximos pasos recomendados.

## Comandos

```bash
python .ai-harness/skills/harness-status/runner.py
python .ai-harness/skills/harness-status/runner.py --json
```
