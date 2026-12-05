# Propuesta de cambio: Seguridad brownfield y soporte multi-stack

```yaml
change_id: "2026-12-05-brownfield-multistack-harness"
title: "Seguridad brownfield en bootstrap/git-publish y soporte multi-stack en preflight"
module: "MOD-harness"
status: CONSOLIDATED
consolidated_at: "2026-12-05"
created_at: "2026-12-05"
author: "agent"
tier: standard
```

---

## 1. Motivación y contexto

Al integrar `harness-launcher` en proyectos ya iniciados (*brownfield*) o monorepositorios multi-stack (p. ej. backend Python + frontend TypeScript), el generador actual sobrescribe archivos sensibles (`AGENTS.md`, `requirements.txt`, `.gitignore`, `.aiignore`, `origin`, `docs/`), `git-publish` ejecuta `git add .` sin límite de tamaño y `preflight` asume un único stack y directorios raíz `lib/` o `src/`.

---

## 2. Delta de especificación

### Invariantes y reglas afectadas
- **[+] Añadido:** `BR-01 [CRITICAL]`: `bootstrap-harness` no sobrescribe sin respaldo archivos existentes del proyecto (`AGENTS.md`, `README*`, `requirements.txt`), fusiona `.gitignore`/`.aiignore` de forma idempotente, no cambia un `origin` existente distinto y solo elimina `docs/` si queda vacío tras borrar los ficheros propios del launcher.
- **[+] Añadido:** `BR-02 [CRITICAL]`: `bootstrap-harness` bloquea la re-ejecución sobre un arnés ya inicializado salvo `--force` o `--adopt`.
- **[+] Añadido:** `BR-03 [CRITICAL]`: `git-publish` valida tamaño máximo de archivos antes de hacer `git add .` y soporta `--paths` y `--tracked-only`.
- **[+] Añadido:** `BR-04 [WARNING]`: `preflight` descubre raíces de código desde `scopes.path_roots` (además de `lib/`, `src/`, `app/`) y soporta múltiples stacks simultáneos (Python, Node/TS, Flutter/Dart, Go) incluyendo parseo de `pyproject.toml`.

---

## 3. Impacto en anclas `@sdd` y contratos `CT-*`

> Obligatorio cuando el cambio modifica (`[~]`) o depreca (`[-]`) una regla o contrato existente.

- [ ] Se han localizado todas las anclas `@sdd` en código para los `BR-*` / `CT-*` modificados (`[~]`) o deprecados (`[-]`).
- [ ] Las anclas `@sdd` de reglas/contratos deprecados (`[-]`) se eliminarán del código en el mismo cambio (cero `SDD-ORPHAN-ANCHOR`).
- [ ] Todas las nuevas reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` tendrán su ancla `@sdd` en código y entrada en el `Mapa de implementación`.
- [ ] Se ha revisado el impacto de los cambios en `CT-*` sobre otros módulos consumidores (`MOD-*`).

---

## 4. Casos límite y compatibilidad hacia atrás

- ¿Rompe consumidores existentes? (Sí/No y mitigación).
- ¿Cómo afecta a la migración de datos o persistencia existente?
- Casos de fallo previstos y cómo se manejan.
