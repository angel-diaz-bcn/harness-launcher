# Tareas: Seguridad brownfield en bootstrap/git-publish y soporte multi-stack en preflight

- [x] Proteger archivos existentes (`AGENTS.md` con respaldo, `README*`, `requirements.txt` con merge) en `bootstrap-harness`
- [x] Fusionar `.gitignore` y `.aiignore` de forma idempotente en lugar de sobrescribir
- [x] Limpiar solo ficheros del launcher en `docs/` y eliminar `docs/` solo si queda vacío
- [x] Añadir modos `--adopt` y `--force` y bloquear re-bootstrap accidental sobre arnés ya inicializado
- [x] Preservar `origin` existente si difiere de la URL del manifiesto (salvo `--force`)
- [x] Añadir guardias de tamaño (`--max-file-mb`, `--allow-large`) y staging selectivo (`--paths`, `--tracked-only`) en `git-publish`
- [x] Soportar múltiples stacks y `scopes.path_roots` en `preflight` (`common.py`, `00_code_quality.py`, `05_dependencies.py`)
- [x] Añadir parseo de `pyproject.toml` en `05_dependencies.py`
