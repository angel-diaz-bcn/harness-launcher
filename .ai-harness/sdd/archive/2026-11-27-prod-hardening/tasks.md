# Tareas de Implementación: Hardening de generadores, sync-sdd multi-target, paridad de tokens y AGENTS

- [x] Limpiar restos de plantillas genéricas en `scope_gen.py`, `design_system_gen.py` y `context_gen.py`.
- [x] Añadir soporte `target_paths` (lista), auditoría `Código -> Spec` de archivos huérfanos, validación de tests y protección contra `PermissionError` en `sync-sdd` y `check_sdd.py`.
- [x] Añadir paridad 1:1 de tokens (`ui.tokens_json` y `ui.tokens_source`) en `harness.config.yaml` y `04_ui_tokens.py`.
- [x] Unificar prefijo cronológico `YYYY-MM-DD-<slug>` en `propose-change`, `sdd_framework.md`, `harness_governance.md` y `proposal.template.md`.
- [x] Añadir especificación funcional de UI (menús, botoneras, modales, interacciones) en `module.template.md` y `sdd_gen.py`.
- [x] Actualizar `AGENTS.md` y `generator.py` para enrutar a `.agents/skills/` y exigir `--strict` / `--check --strict` al cierre.
- [x] Verificar `harness-validator --strict`, `preflight`, `sync-sdd --check --strict` y pruebas de regresión.
