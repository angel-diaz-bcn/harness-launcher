# AGENTS.md — Orquestador del arnés

Punto de entrada obligatorio para cualquier agente de IA en este repositorio.
Este archivo solo enruta: no duplica reglas de producto, arquitectura ni
implementación.

---

## 1. Carga inicial obligatoria (JIT)

Antes de leer código, proponer cambios o escribir archivos, selecciona el perfil de la tarea y carga **solo** los pasos indicados en ese orden (el listado completo de referencia está numerado del 1 al 9):

| Perfil | Cuándo aplica | Pasos a cargar |
|---|---|---|
| `feature` | Nueva funcionalidad o cambio de contrato | 1–9 (completo) |
| `bugfix` | Corrección de fallo puntual (`--bugfix`) | 1, 4, 6, 8, 9 (añadir 5 solo si toca UI) |
| `refactor` | Poda, simplificación o limpieza interna | 1, 4, 6, 8 (aplicando *podar antes de añadir*) |
| `audit` | Revisión, diagnóstico o validación | 1, 2, 7, 8 |

1. `.ai-harness/context/system_identity.md` — rol, postura y poda activa.
2. `.ai-harness/context/harness_governance.md` — reglas del propio arnés.
3. `.ai-harness/context/project_overview.md` — visión y módulos del producto.
4. `.ai-harness/context/architecture_rules.md` — fronteras e invariantes.
5. `.ai-harness/context/ui-design-system.md` y `.ai-harness/design-system/README.md`.
6. `.ai-harness/scopes/block_*.md` — scope del área que se va a tocar.
7. `.ai-harness/context/sdd_framework.md` — metodología OpenSpec (modules, changes, archive).
8. El módulo vivo `.ai-harness/sdd/modules/<modulo>.md` y la propuesta en `changes/` activa, si existe.
9. `.ai-harness/memory/failure_modes.md` — fallos que no deben repetirse.

Si falta el scope o la definición del módulo, detenerse y pedir la definición antes
de implementar.

---

## 2. Niveles de cambio y gobernanza graduada

Antes de escribir código, clasificar la tarea en uno de los tres niveles:

| Nivel | Cuándo aplica | Requisito SDD | Validación requerida |
|---|---|---|---|
| **Fast-Path** | Bugfixes, parches de <3 archivos, ajustes cosméticos | Propuesta ligera obligatoria en `changes/` (`--tier fast_path`) | `propose-change` → `consolidate-change` → Test unitario + `preflight` + `sync-sdd --check --strict` + `--baseline` |
| **Standard** | Nueva funcionalidad, cambio de regla o contrato | Propuesta OpenSpec (`changes/`) | `propose-change` → Revisión humana → `consolidate-change` → Código + tests + `preflight` + `sync-sdd` |
| **Core** | Cambio de arquitectura, protocolo o persistencia | Propuesta OpenSpec + ADR | Flujo Standard + Registro de ADR en `memory/adr/` |

---

## 3. Enrutamiento por tarea

| Tarea | Fuente de verdad | Herramienta |
|---|---|---|
| Inicialización del arnés | `.agents/skills/bootstrap-harness/SKILL.md` | `python .ai-harness/skills/bootstrap-harness/runner.py` |
| Configuración estructural | `harness.config.yaml` | — |
| Descubrimiento de skills | `.ai-harness/skills/registry.yaml` | — |
| Visión de producto | `context/project_overview.md` | — |
| Arquitectura y fronteras | `context/architecture_rules.md` | — |
| Estructura de código | `context/project_structure.md` | — |
| Estándares de código | `context/coding_standards.md` | — |
| Diseño y tokens | `context/ui-design-system.md` y `design-system/` | — |
| Seguridad y privacidad | `context/security_privacy.md` | — |
| Glosario | `context/glossary.md` | — |
| Plataformas | `context/platform_matrix.md` | — |
| Testing | `context/testing_guidelines.md` | — |
| Límites de escritura | `scopes/block_*.md` | — |
| Módulos consolidados | `.ai-harness/sdd/modules/` | — |
| Propuesta de cambio (delta) | `.agents/skills/propose-change/SKILL.md` | `python .ai-harness/skills/propose-change/runner.py` |
| Consolidación de cambio | `.agents/skills/consolidate-change/SKILL.md` | `python .ai-harness/skills/consolidate-change/runner.py` |
| Validación de producto | `.agents/skills/preflight/SKILL.md` | `python .ai-harness/skills/preflight/runner.py` |
| Validación del arnés | `.agents/skills/harness-validator/SKILL.md` | `python .ai-harness/skills/harness-validator/runner.py --strict` |
| Auditoría spec↔código | `.agents/skills/sync-sdd/SKILL.md` | `python .ai-harness/skills/sync-sdd/runner.py --check --strict` |
| Panel de salud | `.agents/skills/harness-status/SKILL.md` | `python .ai-harness/skills/harness-status/runner.py` |
| Construcción end-to-end | `.agents/skills/app-builder/SKILL.md` | `python .ai-harness/skills/app-builder/runner.py` |
| Arranque de la app | `.agents/skills/launch-app/SKILL.md` | `python .ai-harness/skills/launch-app/runner.py` |
| Publicación Git | `.agents/skills/git-publish/SKILL.md` | `python .ai-harness/skills/git-publish/runner.py` solo bajo demanda |

---

## 4. Reglas de trabajo

- **OpenSpec-First absoluto (Regla #1 — Cero cambios sin registro):** está terminantemente prohibido crear, editar o borrar código sin registro previo en `.ai-harness/sdd/changes/` (`propose-change`). Aplica **siempre**, tanto si el usuario aporta una propuesta como si pide cualquier cambio o hotfix directamente desde el chat: primero se registra la propuesta, se consolida en `modules/` y luego se implementa.
- **Sin invención:** si falta un dato, se registra como pregunta abierta y se detiene la implementación.
- **Configuración primero:** un cambio de estructura del arnés empieza en `harness.config.yaml`, no en el código de un validador.
- **Inmutabilidad del arnés:** el agente no debe modificar scripts en `.ai-harness/skills/`, `.ai-harness/context/` ni `harness.config.yaml` durante tareas de desarrollo de producto.
- **Privacidad:** cero telemetría de usuario.
- **Foco universal:** todo control debe ser navegable con teclado o D-Pad.
- **Diseño:** solo tokens de `design-system/tokens.json`; prohibido HEX literal.
- **Ortografía y mayúsculas:** escribir en español correcto; mayúsculas solo donde corresponde según la ortografía del español, sin *Title Case* anglosajón (`harness_governance.md` §13).
- **Git:** `git push` solo con instrucción explícita del usuario.

---

## 5. Cierre de tarea

Antes de declarar una tarea terminada:

1. Ejecutar `python .ai-harness/skills/consolidate-change/runner.py <change_id>` para aplicar el cambio y archivar toda propuesta terminada de `.ai-harness/sdd/changes/` en `.ai-harness/sdd/archive/` (no dejar propuestas completadas en `changes/`).
2. Ejecutar `python .ai-harness/skills/harness-validator/runner.py --strict`.
3. Ejecutar `python .ai-harness/skills/preflight/runner.py`.
4. Ejecutar `python .ai-harness/skills/sync-sdd/runner.py --check --strict` (en modo `--strict`, falla si quedan propuestas `READY_TO_CONSOLIDATE` sin archivar).
5. Corregir la causa raíz de cualquier fallo; no reejecutar a ciegas.
6. Actualizar el módulo maestro, anclas `@sdd`, `Mapa de Implementación` y refrescar con `sync-sdd --baseline`.

---

## 6. Documentación del arnés

El directorio `docs/` explica qué es cada pieza, por qué existe y qué valida.
No forma parte del núcleo copiable: al trasladar el arnés a un proyecto nuevo
se copian solo los elementos listados en `MANIFEST.md`.
