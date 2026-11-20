---
name: sync-sdd
description: Audita bidireccionalmente que cada módulo vivo en modules/, su código en disco, sus anclas @sdd y las propuestas en changes/ estén 100% alineados.
---

# Sync SDD (OpenSpec + Spec Anchor)

Sensor determinista bidireccional (`spec ↔ código`) entre la verdad consolidada de `modules/`, las anclas semánticas `@sdd` en el código fuente, el `Mapa de Implementación`, las tareas en curso en `changes/` y la línea base en `memory/sync-state.json`.

## Comandos

```bash
python .ai-harness/skills/sync-sdd/runner.py --check     # auditoría sin mutar sync-state.json (falla en deriva)
python .ai-harness/skills/sync-sdd/runner.py --strict    # exige anclas @sdd en todo BR-*/CT-*, símbolos y 0 tareas abiertas
python .ai-harness/skills/sync-sdd/runner.py --baseline  # registra los hashes actuales de spec y código
python .ai-harness/skills/sync-sdd/runner.py --tier fast # auditoría informativa para modo fast-path
python .ai-harness/skills/sync-sdd/runner.py --json      # salida JSON estructurada
```

## Hallazgos y estados de alineación

| Estado / Código | Significado |
|---|---|
| `PRESENT` | Módulo y código existen y coinciden con la línea base (`mod_hash` y `target_hash`) |
| `DIVERGED` | La spec, el código en `target_path` o ambos han cambiado desde la última línea base |
| `MISSING` | El `target_path` declarado en el módulo no existe en el repositorio |
| `SDD-ORPHAN-ANCHOR` | Comentario `@sdd <ID>` en código cuyo ID no existe en su módulo correspondiente (`exit 1`) |
| `SDD-UNANCHORED-SPEC` | Regla `BR-*` o contrato `CT-*` sin ancla `@sdd` en código (`WARNING` en `--check`, `exit 1` en `--strict`) |
| `SDD-MAP-MISSING` | Ruta declarada en `Mapa de Implementación` que no existe en disco (`exit 1`) |
| `PENDING_TASKS` | Propuesta en `changes/` con tareas `[ ]` pendientes |
| `READY_TO_CONSOLIDATE` | Todas las tareas de `tasks.md` completadas (`[x]`); listo para `/consolidate-change` |

## Cuándo usarla

- Tras completar la implementación de un cambio y colocar las anclas `@sdd` (`--check` y luego `--baseline`).
- Tras un parche `Fast-Path` para comprobar si afectó a contratos o reglas del módulo.
- Antes de publicar en Git o solicitar revisión de PR/MR.
