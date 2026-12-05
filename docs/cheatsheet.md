# Cheatsheet

Una página. Comandos, rutas, reglas y a dónde va cada cosa.

---

## 1. Comandos

```bash
# Instalación del tooling (una vez)
python -m pip install -r requirements.txt

# Inicialización asistida del arnés (nuevo proyecto o tras fork)
python .ai-harness/skills/bootstrap-harness/runner.py --interactive

# Panel unificado y construcción end-to-end
python .ai-harness/skills/harness-status/runner.py
python .ai-harness/skills/app-builder/runner.py --phase 1
python .ai-harness/skills/harness-validator/runner.py --strict
python .ai-harness/skills/preflight/runner.py
python .ai-harness/skills/sync-sdd/runner.py --check --strict
python .ai-harness/skills/harness-status/runner.py

# Modo estricto y salida JSON
python .ai-harness/skills/harness-validator/runner.py --strict --json

# Auditoría OpenSpec + Spec Anchor y baseline
python .ai-harness/skills/sync-sdd/runner.py --check --strict
python .ai-harness/skills/sync-sdd/runner.py --baseline

# Propuestas y consolidación OpenSpec (prefijo YYYY-MM-DD)
python .ai-harness/skills/propose-change/runner.py add-oauth --module MOD-auth --title "Google OAuth"
python .ai-harness/skills/propose-change/runner.py fix-units --module MOD-core --bugfix --repro "pytest -k units"
python .ai-harness/skills/consolidate-change/runner.py 2026-11-27-add-oauth

# Revisión adversaria opcional del diff (bajo demanda)
python .ai-harness/skills/diff-review/runner.py

# Arranque (stack Flutter)
python .ai-harness/skills/launch-app/runner.py --list

# Publicación (solo bajo petición explícita)
python .ai-harness/skills/git-publish/runner.py status
```

| Exit | Significado |
|---|---|
| 0 | Sin fallos |
| 1 | Hay fallos de validación |
| 2 | Faltan dependencias del tooling |

---

## 2. Rutas

| Quiero... | Voy a |
|---|---|
| Saber qué leer primero | `AGENTS.md` |
| Cambiar la estructura del arnés | `harness.config.yaml` |
| Escribir una regla nueva | `.ai-harness/context/` o un scope |
| Saber dónde puedo escribir | `.ai-harness/scopes/` |
| Consultar la verdad de un módulo | `.ai-harness/sdd/modules/` |
| Proponer un cambio aislado (delta) | `.ai-harness/sdd/changes/` (`/propose-change`) |
| Consolidar y archivar un cambio | `.ai-harness/sdd/archive/` (`/consolidate-change`) |
| Añadir un valor visual | `.ai-harness/design-system/tokens.json` |
| Registrar un error recurrente | `.ai-harness/memory/failure_modes.md` |
| Documentar una decisión | `.ai-harness/memory/decisions/` |
| Añadir un validador | `.ai-harness/skills/<skill>/` + `registry.yaml` |
| Explicar el arnés | `docs/` |

---

## 3. Claves de configuración

| Clave | Para qué |
|---|---|
| `project.name` / `.slug` / `.stack` | Identidad del proyecto |
| `context.required` | Documentos normativos obligatorios |
| `context.agents_must_reference` | Referencias obligatorias en `AGENTS.md` |
| `scopes.required` | Scopes obligatorios |
| `scopes.path_roots` | Rutas autorizadas |
| `scopes.forbidden_paths` | Rutas protegidas del arnés |
| `sdd.engine` / `sdd.strict_sdd_first` | Motor OpenSpec y bloqueo SDD-First absoluto |
| `sdd.tiers` | Gobernanza graduada (`fast_path` / `standard` / `core`, todos con propuesta) |
| `memory.failure_prefix` / `.min_failure_modes` | Memoria |
| `legacy_terms` | Términos heredados prohibidos |
| `architecture.features` | Features declaradas |
| `architecture.forbidden_by_feature` | Fronteras entre features |
| `architecture.forbidden_packages` | Dependencias prohibidas |
| `ui.tokens_json` / `ui.tokens_source` | Paridad 1:1 de tokens en `preflight` |
| `ui.token_feature` | Feature con navegación por foco |
| `invariants.profile` | Perfil de checks (`none` / `streaming`) |

---

## 4. Reglas que no se negocian

1. **SDD-First absoluto:** nada se cambia sin propuesta previa en `changes/` (`propose-change`), ni siquiera en `Fast-Path` o peticiones desde el chat.
2. Una regla, un archivo. Si aparece dos veces, una copia está mal.
3. Un fallo se corrige en la causa raíz, nunca desactivando el check.
4. Prohibidos los valores visuales literales fuera del tema.
5. Prohibida la telemetría de usuario y las dependencias de analítica.
6. `git push` solo con instrucción explícita.
7. Si falta información, se detiene el trabajo y se pregunta.

---

## 5. Decisiones rápidas

**¿Dónde escribo esta regla?**
→ Si es del sistema: `context/`. Si es un límite de escritura: `scopes/`. Si es
de una unidad concreta: la spec. Nunca en `AGENTS.md`.

**¿Necesito un ADR?**
→ Si la decisión afecta a dependencias, licencias, persistencia, rendimiento o
fronteras entre módulos: sí.

**¿Necesito un modo de fallo?**
→ Si el error puede repetirse y tiene una verificación concreta: sí.

**¿Necesito una skill nueva?**
→ Si la comprobación es repetible y determinista: sí. Si es juicio humano: no,
documenta el criterio en `context/`.

**¿Cómo tramito un cambio?**
→ ¿Parche o bugfix (<3 archivos)? **Fast-Path** (`propose-change --tier fast_path` → `consolidate-change` → código + `@sdd` + test + `preflight` + `sync-sdd --check --strict` + `--baseline`).
→ ¿Nueva feature o cambio de contrato? **OpenSpec** (`propose-change` → `consolidate-change` → código + `@sdd` + tests).
→ ¿Cambio de arquitectura? **OpenSpec + ADR**.

---

## 6. Antes de decir "terminado"

```
harness-validator --strict  0
preflight                   0
sync-sdd --check --strict   0  (y sync-sdd --baseline tras consolidar)
harness-status              0
spec, anclas @sdd y Mapa de Implementación actualizados
failure_modes actualizado si el error era recurrente
```
