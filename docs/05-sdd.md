# 05 — SDD: Especificaciones Vivas y Metodología OpenSpec + Spec Anchor

## Qué es

El subsistema SDD (Spec-Driven Development) adopta el estándar **OpenSpec + Spec Anchor (SDD Anchor)**: un ciclo donde las especificaciones nunca envejecen, se mantienen ancladas bidireccionalmente al código fuente y **ningún cambio se ejecuta sin registro previo**.

El principio fundamental es la paridad continua entre:
1. **Estado Consolidado Vivo** (`.ai-harness/sdd/modules/`)
2. **Deltas de Cambio** (`.ai-harness/sdd/changes/`)
3. **Código fuente, tests y anclas `@sdd`** (verificados por `sync-sdd`)

---

## Regla #1 Absoluta: SDD-First (Nada sin registro)

> **Prohibido hacer nada que no quede registrado, NADA.**

- Ningún archivo de código puede crearse, editarse ni borrarse sin una propuesta previa en `.ai-harness/sdd/changes/` (`propose-change`).
- Aplica **siempre**, tanto si el usuario aporta un `proposal.md` como si pide cualquier cambio o hotfix **directamente desde el chat** (incluido `Fast-Path` <3 archivos).
- `git-publish` bloquea automáticamente cualquier publicación de código que no tenga registro SDD asociado (`[SDD-FIRST-VIOLATION]`).

---

## Anatomía de un Módulo Vivo (`modules/<modulo>.md`)

En **OpenSpec + Spec Anchor**:
- Cada capacidad del sistema —incluidos **motores de cálculo, stores globales, FSMs y capas de persistencia** (`MOD-<nombre>-engine.md`)— vive en un único archivo maestro en `modules/`.
- **Cabecera YAML:** `module_id` (`MOD-*`), `name`, `target_path` (o lista `target_paths:` si abarca múltiples carpetas/archivos), `scope`, `owner`, `version`, `last_updated`.
- **1. Propósito y Responsabilidades:** *Lo que hace*, *Lo que NO hace (fronteras)* y *Dependencias explícitas*.
- **2. Contratos y Tipos Públicos (`CT-*`):** firmas fieles al código real (no pseudocódigo inventado).
- **3. Reglas de Negocio e Invariantes (`BR-*`):** reglas individuales con severidad explícita (`[CRITICAL]`, `[WARNING]`, `[INFO]`). **Prohibido agrupar rangos** (ej. `BR-001..010`).
- **4. Flujos y Procesos Clave:** secuencias, estados y —si el módulo tiene interfaz— **Especificación Funcional de UI** (menús, botoneras, modales, controles táctiles e interacciones).
- **5. Mapa de Implementación:** tabla con `Contrato / Flujo`, `Símbolo de Código`, `Ruta en Disco` (archivo real, nunca carpeta) y `Pruebas Unitarias` (archivo de test real en disco).

---

## Anclas Semánticas `@sdd` en Código (100% Bidireccional)

Todas las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` declarados en `modules/*.md` deben anclarse directamente en el código fuente junto a la función, condicional o interfaz que los implementa:

- **TS / JS / Dart / Go / Rust:** `// @sdd BR-01` o `// @sdd CT-01`
- **Python / Shell / YAML:** `# @sdd BR-01` o `# @sdd CT-01`
- **Con ámbito explícito (si hay ambigüedad):** `// @sdd MOD-auth:BR-01`

> **Importante:** `sync-sdd` **no** inserta anclas automáticamente; las coloca el agente o desarrollador al implementar. Tampoco se permite el *anchor stuffing* (apilar todas las anclas en la cabecera del archivo sin proximidad a la lógica).

---

## Estructura de Directorios

```text
.ai-harness/sdd/
├── modules/                        # Living Specs: la verdad actual consolidada
│   ├── README.md                   # Catálogo de capacidades y motores
│   ├── core.md                     # Contratos base y utilidades transversales
│   └── auth.md                     # Capacidad viva de autenticación
│
├── changes/                        # Deltas activos (en revisión o implementación)
│   └── [YYYY-MM-DD]-[slug]/        # Prefijo con fecha completa para orden cronológico
│       ├── proposal.md             # Qué cambia (+ / ~ / -) e impacto en @sdd
│       └── tasks.md                # Checklist de tareas técnicas [ ] / [x]
│
├── archive/                        # Memoria histórica inmutable (no se borra: conserva trazabilidad de cada delta)
│   └── [YYYY-MM-DD]-[slug]/        # Cambios ya consolidados e implementados
│
└── templates/                      # Plantillas canónicas
    ├── module.template.md
    ├── proposal.template.md
    └── tasks.template.md
```

---

## El Flujo de Trabajo en 5 Pasos

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Desarrollador
    participant Agent as Agente IA
    participant SDD as sdd/ (OpenSpec)
    participant Code as Código (src/ o lib/)

    Dev->>Agent: 1. Pide un cambio (por chat o proposal)
    Agent->>SDD: Registra propuesta en changes/YYYY-MM-DD-slug/ (/propose-change)
    Dev-->>Dev: 2. Revisa el delta en 2 min
    Agent->>SDD: 3. Consolida en modules/ y archiva (/consolidate-change)
    Agent->>Code: 4. Implementa código, anclas @sdd y tests según tasks.md
    Agent->>SDD: 5. Audita con sync-sdd --check --strict y fija --baseline
```

---

## Gobernanza Graduada (Todos con Registro Obligatorio)

| Nivel | Cuándo aplica | Exigencia SDD | Verificación |
|---|---|---|---|
| **Fast-Path** | Hotfixes, tweaks visuales, parches de <3 archivos | Propuesta ligera obligatoria (`--tier fast_path`) | `propose-change` → `consolidate-change` → Test + `preflight` + `sync-sdd --check --strict` + `--baseline` |
| **Standard** | Nuevas funcionalidades, reglas o contratos | Propuesta OpenSpec completa | `propose-change` → `consolidate-change` → `preflight` + `sync-sdd --check --strict` + `--baseline` |
| **Core** | Cambios arquitecturales, base de datos o protocolos | Propuesta OpenSpec + ADR | Nivel Standard + Registro de ADR en `memory/decisions/` |

---

## Auditoría Determinista (`sync-sdd`)

El validador `python .ai-harness/skills/sync-sdd/runner.py --check --strict` audita automáticamente:
1. **Deriva por hash (`memory/sync-state.json`):** compara `mod_hash` (spec) y `target_hash` (uno o varios `target_paths`, archivos o directorios recursivos).
2. **Mapa de Implementación:** comprueba que cada `Ruta en Disco` es un archivo real existente, que su símbolo existe en el archivo y que el archivo de `Pruebas Unitarias` existe en disco.
3. **Anclas `@sdd` bidireccionales:** detecta anclas huérfanas (`SDD-ORPHAN-ANCHOR`), reglas/contratos sin ancla en código (`SDD-UNANCHORED-SPEC`) y *anchor stuffing* (`SDD-ANCHOR-STUFFING`).
4. **Cobertura `Código → Spec`:** detecta archivos fuente en `src/`, `lib/` o `scripts/` fuera de todo `MOD-*` (`uncovered_source_files`).
5. **Tareas activas:** bloquea si quedan tareas `[ ]` abiertas en `changes/`.
