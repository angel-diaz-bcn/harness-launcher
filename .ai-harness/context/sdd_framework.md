# Framework SDD y gobernanza OpenSpec + Spec Anchor

## 1. OpenSpec + Spec Anchor (SDD Anchor)

A diferencia de un enfoque *Spec-first* tradicional (donde la especificación se redacta únicamente al inicio y luego queda obsoleta respecto al código), este arnés implementa **OpenSpec + Spec Anchor**:

- La especificación en `.ai-harness/sdd/modules/*.md` es una **verdad viva**, versionada en Git y **anclada bidireccionalmente** al código fuente durante todo el ciclo de vida del proyecto.
- Toda modificación de comportamiento, contrato o regla crítica mantiene paridad verificable entre tres planos:
  1. **Spec viva (`modules/<modulo>.md`)**
  2. **Código en disco y anclas semánticas (`@sdd`)**
  3. **Línea base criptográfica (`.ai-harness/memory/sync-state.json`)**

---

## 2. Regla de Sincronización Bidireccional

Ninguna funcionalidad o modificación de reglas se programa fuera de este protocolo:

### Flujo `Standard` y `Core` (Spec → Consolidación → Código → Baseline)
1. **Propuesta (Delta):** se genera `changes/<YYYY-MM-DD>-<slug>/proposal.md` y `tasks.md` indicando qué añade (`[+]`), modifica (`[~]`) o depreca (`[-]`) del módulo maestro.
2. **Revisión Humana:** el desarrollador valida el impacto conceptual, de contratos `CT-*` y de anclas `@sdd` sin sobrecarga cognitiva.
3. **Consolidación:** se actualiza la verdad viva en `modules/<modulo>.md` y la propuesta se traslada a `archive/<YYYY-MM-DD>-<slug>/` mediante `consolidate-change`.
4. **Implementación:** se implementa el código guiándose por `tasks.md`, actualizando las anclas `@sdd` y el `Mapa de Implementación`.
5. **Auditoría y Baseline:** se ejecutan `sync-sdd --check` y `preflight`, y tras validar el cierre se refresca la línea base con `sync-sdd --baseline`.

### Regla #1 Absoluta: Nada sin registro SDD-First
- **Prohibido hacer nada que no quede registrado:** ningún cambio de código (feature, refactor, bugfix o ajuste) puede realizarse sin una propuesta previa en `.ai-harness/sdd/changes/` (`propose-change`) que se consolide en `modules/` y se archive en `archive/`.
- **Peticiones desde el chat:** si el usuario solicita un cambio directamente en el chat sin haber creado un `proposal.md`, el agente **debe** ejecutar primero `propose-change` (usando `--tier fast_path` si es un parche <3 archivos, o `standard`/`core` según corresponda) antes de modificar cualquier archivo de código.

### Flujo `Fast-Path` (Parche <3 archivos — también con registro obligatorio)
1. **Registro obligatorio:** el agente crea la propuesta ligera en `changes/<YYYY-MM-DD>-<slug>/` con `propose-change <slug> --tier fast_path`.
2. **Consolidación y Código:** si altera `CT-*`, `BR-*` o rutas del `Mapa de Implementación`, actualiza `modules/<mod>.md` y consolida con `consolidate-change`; implementa el parche y sus anclas `@sdd`.
3. **Auditoría y Baseline:** ejecuta `preflight` y `sync-sdd --check --strict`, y refresca la línea base con `sync-sdd --baseline`.

---

## 3. Gobernanza Graduada: Tres Niveles de Rigor

| Nivel | Cuándo aplica | Requisito SDD | Verificación |
|---|---|---|---|
| **Fast-Path** | Parches, hotfixes, ajustes de <3 archivos | Propuesta ligera obligatoria (`--tier fast_path`) en `changes/` → `archive/` | `propose-change` → `consolidate-change` → Test unitario + `preflight` + `sync-sdd --check --strict` + `--baseline` |
| **Standard** | Nueva funcionalidad, cambio de regla o contrato | Propuesta OpenSpec completa (`changes/`) | `propose-change` → `consolidate-change` → `preflight` + `sync-sdd --check` + `--baseline` |
| **Core** | Cambios estructurales, arquitectura, protocolo, persistencia | Propuesta OpenSpec + ADR | Estándar + Registro de ADR en `memory/adr/` |

---

## 4. Cobertura de Módulos Core, Motores y Estado

La arquitectura OpenSpec **no se limita a pantallas UI o endpoints**:

- Los **stores globales**, **motores de cálculo**, **algoritmos de dominio**, **orquestadores/FSM** y **capas de persistencia complejas** deben contar con su propio módulo vivo dedicado en `.ai-harness/sdd/modules/` (por ejemplo, `MOD-<nombre>-engine.md` o `MOD-<capa>.md`).
- Está prohibido ocultar reglas de negocio críticas o contratos de estado internos únicamente dentro de los módulos de UI o controladores que los consumen.

---

## 5. Convención Oficial de Anclas Semánticas (`@sdd`)

Para vincular el código crítico directamente con su especificación viva sin contaminar el codebase, se define una sintaxis única, ligera y agnóstica de lenguaje:

- **TS / JS / Dart / Go / C / Java / Rust:**
  - `// @sdd BR-01`
  - `// @sdd CT-01`
- **Python / Shell / YAML:**
  - `# @sdd BR-01`
  - `# @sdd CT-01`
- **Con ámbito explícito de módulo** (obligatorio si existe ambigüedad entre módulos que comparten un directorio):
  - `// @sdd MOD-auth:BR-01`
  - `# @sdd MOD-pricing-engine:CT-02`

### Regla de higiene y responsabilidad bidireccional de anclas
- Anclar **todas** las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos públicos `CT-*` del módulo vivo.
- **Prohibido** anclar boilerplate, getters triviales, imports o ajustes visuales cosméticos sin regla asociada.
- **`sync-sdd` no inserta comentarios `@sdd` automáticamente:** es responsabilidad explícita del agente o desarrollador colocar `// @sdd BR-XXX` / `# @sdd CT-XX` en la función, condicional o contrato que implementa cada regla o contrato durante la fase de implementación.
- La trazabilidad es **100% bidireccional**:
  - **Código → Spec (`SDD-ORPHAN-ANCHOR`):** si una regla o contrato se depreca (`[-]`) o renombra en la spec, su ancla en código debe eliminarse o actualizarse en el mismo cambio.
  - **Spec → Código (`SDD-UNANCHORED-SPEC`):** toda regla `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y todo contrato `CT-*` declarado en `modules/*.md` debe tener al menos un comentario `@sdd <ID>` en su `target_path` (advertencia en `--check`; error bloqueante en `--strict` o si `sdd.require_all_anchors: true`).

---

## 6. Taxonomía de Directorios

```text
.ai-harness/sdd/
├── modules/                        # Verdad viva consolidada (Living Specs por capacidad y motor)
│   ├── README.md                   # Catálogo de módulos (dominio, core, motores, UI)
│   ├── core.md                     # Contratos base y utilidades transversales
│   ├── <nombre>-engine.md          # Motores de cálculo, stores o persistencia compleja
│   └── ...                         # Módulos del dominio
├── changes/                        # Propuestas activas (en revisión o implementación)
│   └── [YYYY-MM-DD]-[slug]/
│       ├── proposal.md             # Delta de cambio (+ / ~ / -) e impacto en @sdd
│       └── tasks.md                # Checklist de tareas y puertas deterministas
├── archive/                        # Histórico de cambios consolidados
│   └── [YYYY-MM-DD]-[slug]/        # Propuestas implementadas (inmutables)
└── templates/                      # Plantillas canónicas
    ├── module.template.md
    ├── proposal.template.md
    └── tasks.template.md
```

---

## 7. Estructura de un Módulo Vivo (`modules/<modulo>.md`)

Cada módulo agrupa en un único documento todo lo relativo a una capacidad o motor:
- **Cabecera YAML:** `module_id` (`MOD-*`), `name`, `target_path`, `scope`, `owner`, `version`, `last_updated`.
- **1. Propósito y Responsabilidades:** *Lo que hace* y *Lo que NO hace (Fronteras explícitas)*, incluyendo dependencias con otros `MOD-*` o stores compartidos.
- **2. Contratos y Tipos Públicos (`CT-*`):** Definiciones fieles a los tipos/interfaces reales del código e invariantes por contrato.
- **3. Reglas de Negocio e Invariantes (`BR-*`):** Reglas individuales con severidad explícita (`CRITICAL`, `WARNING`, `INFO`). Prohibido agrupar rangos (ej. `BR-001..010`).
- **4. Flujos y Procesos Clave:** Secuencias y transiciones de estado del módulo.
- **5. Mapa de Implementación:** Tabla con rutas exactas en disco, símbolos exportados reales y archivo de test/verificación asociado.

---

## 8. Auditoría Determinista (`sync-sdd`)

El runner `python .ai-harness/skills/sync-sdd/runner.py` actúa como sensor determinista de **Spec Anchor** y audita:
1. **Deriva por hash (`memory/sync-state.json`):** compara el hash de cada `modules/*.md` (`spec_hash`) y de su `target_path` completo (`target_hash`, archivo o directorio recursivo) frente a la última línea base.
2. **Mapa de Implementación:** verifica que cada ruta declarada en la columna `Ruta en Disco` existe realmente en el repositorio (y en `--strict`, que el símbolo aparece en el archivo).
3. **Anclas semánticas `@sdd` bidireccionales:** escanea comentarios `@sdd` dentro de los `target_path` y reporta `SDD-ORPHAN-ANCHOR` si referencian un `BR-*` o `CT-*` inexistente/deprecado, así como `SDD-UNANCHORED-SPEC` si cualquier regla `BR-*` (`CRITICAL`, `WARNING`, `INFO`) o contrato `CT-*` de la spec carece de ancla `@sdd` en código.
4. **Cambios activos en `changes/`:** reporta propuestas con tareas `- [ ]` abiertas y bloquea en cierre/modo estándar si quedan pendientes.
