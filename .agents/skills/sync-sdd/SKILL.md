---
name: sync-sdd
description: Audita que cada módulo vivo en modules/, sus rutas del Mapa de Implementación, sus anclas @sdd en código y cada propuesta en changes/ estén alineados con la línea base.
---

# Sync SDD (OpenSpec + Spec Anchor)

Sensor determinista que verifica la paridad bidireccional entre `modules/*.md`, el código en `target_path`, las anclas `@sdd` y las propuestas en `changes/`.

## Comandos

```bash
python .ai-harness/skills/sync-sdd/runner.py              # auditoría completa
python .ai-harness/skills/sync-sdd/runner.py --check      # verifica deriva de hashes, rutas y anclas sin escribir estado
python .ai-harness/skills/sync-sdd/runner.py --strict     # añade verificación de símbolos en archivos y falla ante cualquier tarea abierta
python .ai-harness/skills/sync-sdd/runner.py --baseline   # registra los hashes actuales (spec + código) como línea base
python .ai-harness/skills/sync-sdd/runner.py --tier fast  # auditoría informativa rápida para Fast-Path (<3 archivos)
python .ai-harness/skills/sync-sdd/runner.py --json       # salida JSON estructurada
```

## Comprobaciones que ejecuta

1. **Deriva por hash (`memory/sync-state.json`):** compara `mod_hash` (spec) y `target_hash` (archivo o directorio recursivo) contra el último baseline.
2. **Mapa de Implementación:** comprueba que cada ruta de `Ruta en Disco` y su archivo de test en `Pruebas / Verificación` existen realmente en el repositorio (y en `--strict`, que `Ruta en Disco` apunta a un archivo y su símbolo aparece en él).
3. **Anclas `@sdd` bidireccionales y cobertura de código:** escanea comentarios `// @sdd ...` y `# @sdd ...` dentro de `target_path`:
   - **Código → Spec (`SDD-ORPHAN-ANCHOR`):** falla si un comentario en código referencia un `BR-*` o `CT-*` inexistente o deprecado.
   - **Spec → Código (`SDD-UNANCHORED-SPEC`):** detecta cualquier regla `BR-*` (`CRITICAL`, `WARNING`, `INFO`) o contrato `CT-*` en `modules/*.md` sin ancla `@sdd` en código (`WARNING` en `--check`; fallo bloqueante en `--strict` o `sdd.require_all_anchors: true`). `sync-sdd` no inserta anclas automáticamente; es responsabilidad del agente/desarrollador añadirlas al implementar.
   - **Anchor stuffing (`SDD-ANCHOR-STUFFING`):** advierte si varias anclas `@sdd` están apiladas en la cabecera del archivo en lugar de junto a la lógica.
   - **Carpetas sin módulo:** informa directorios en `src/` o `lib/` que no están cubiertos por ningún `target_path`.
4. **Propuestas en `changes/`:** detecta tareas `- [ ]` abiertas antes de cerrar un cambio.

## Estados de alineación

| Estado | Significado |
|---|---|
| `PRESENT` | El módulo existe, su target existe y coincide con la línea base |
| `DIVERGED` | La spec o el código en `target_path` han cambiado respecto a la última línea base |
| `MISSING` | El `target_path` declarado en el módulo no existe en el repositorio |
| `PENDING_TASKS` | La propuesta en `changes/` tiene tareas pendientes (`[ ]`) |
| `READY_TO_CONSOLIDATE` | Todas las tareas de `tasks.md` están completadas (`[x]`); listo para `/consolidate-change` |
| `N/A` | Módulo sin target declarado o sin tareas ejecutables |

## Cuándo usarla

- Tras completar la implementación de un cambio (`--check` y luego `--baseline`).
- Tras un parche `Fast-Path` (<3 archivos) para comprobar si afectó a `CT-*`/`BR-*`/rutas y refrescar `--baseline`.
- Antes de publicar en Git o solicitar revisión de PR.
