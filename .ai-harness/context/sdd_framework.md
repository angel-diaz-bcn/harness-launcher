# Framework SDD y gobernanza OpenSpec + Spec Anchor

## 1. De Spec-First a OpenSpec + Spec Anchor (SDD Anchor)

Muchos flujos tradicionales aplican un enfoque **Spec-first**: se redacta una especificación al inicio del proyecto para arrancar el desarrollo y, conforme el código evoluciona, el documento queda desactualizado y se convierte en papel mojado.

Este arnés implementa **OpenSpec + Spec Anchor (SDD Anchor)**:
- **Spec-first (solo inicio):** la especificación sirve únicamente como documento de arranque; el código diverge sin control.
- **Spec Anchor (verdad viva bidireccional):** cada módulo en `.ai-harness/sdd/modules/MOD-*.md` actúa como **ancla viva** versionada en Git y sincronizada bidireccionalmente (`spec ↔ código`) durante todo el ciclo de vida del producto. Ni el código puede contradecir la spec, ni la spec puede quedar huérfana respecto al código real en disco.

> **Regla de oro:** primero se propone el delta aislado (`changes/`), se revisa en 2 minutos, se consolida en el módulo vivo (`modules/`), se implementa el código colocando anclas semánticas `@sdd` y actualizando el `Mapa de Implementación`, y finalmente se audita de forma determinista con `sync-sdd --check` y `sync-sdd --baseline`.

---

## 2. Regla de Sincronización Bidireccional (`spec ↔ código`)

### Flujo `Standard` y `Core`
1. **Propuesta (Delta):** `propose-change` genera `changes/<YYYY-MM>-<slug>/proposal.md` y `tasks.md` indicando qué añade (`+`), modifica (`~`) o depreca (`-`) del módulo maestro y su impacto en anclas `@sdd`.
2. **Revisión Humana:** el desarrollador valida el impacto conceptual sin sobrecarga cognitiva.
3. **Consolidación:** `consolidate-change` actualiza la verdad viva en `modules/<modulo>.md` y traslada la propuesta a `archive/<YYYY-MM>-<slug>/`.
4. **Implementación y Anclaje:** el agente o desarrollador implementa el código respetando los contratos `CT-*` y reglas `BR-*`, coloca las anclas `@sdd` correspondientes en el código fuente y actualiza el `Mapa de Implementación` del módulo.
5. **Auditoría y Línea Base:** se ejecuta `sync-sdd --check` (junto con `harness-validator` y `preflight`) para verificar 100% de trazabilidad bidireccional y se cierra la entrega registrando los hashes con `sync-sdd --baseline`.

### Flujo `Fast-Path` (< 3 archivos, hotfixes)
Si el código se modifica primero sin propuesta previa en `changes/`:
1. Es **obligatorio** ejecutar `sync-sdd --check` tras el parche.
2. Si el cambio afecta a contratos `CT-*`, reglas `BR-*` o rutas/símbolos del `Mapa de Implementación`, es obligatorio actualizar `modules/<modulo>.md` y sus anclas `@sdd` en código.
3. Refrescar la línea base criptográfica con `sync-sdd --baseline`.

---

## 3. Gobernanza Graduada: Tres Niveles de Rigor

| Nivel | Cuándo aplica | Requisito SDD | Verificación |
|---|---|---|---|
| **Fast-Path** | Parches, hotfixes, ajustes de <3 archivos | Sin propuesta formal; sincronizar spec si afecta `CT-*`/`BR-*` | Test unitario + `preflight --tier fast` + `sync-sdd --check` + `--baseline` |
| **Standard** | Nueva funcionalidad, cambio de regla o contrato | Propuesta OpenSpec completa | `propose-change` → `consolidate-change` → `@sdd` → `preflight` + `sync-sdd --check` + `--baseline` |
| **Core** | Cambios estructurales, protocolo, persistencia | Propuesta OpenSpec + ADR | Estándar + Registro de ADR en `memory/adr/` |

---

## 4. Cobertura de Módulos Core / Motor / Estado

Los stores globales, motores de cálculo, algoritmos de dominio, máquinas de estados finitos (FSMs) y capas de persistencia complejas **deben** tener su propio módulo vivo dedicado (por ejemplo `MOD-<nombre>-engine.md` o `MOD-<capa>.md`) en `.ai-harness/sdd/modules/`.

**Prohibido:** ocultar motores de cálculo, estados globales o lógica de persistencia compleja dentro de módulos de UI o controladores superficiales sin su especificación `MOD-*` propia.

---

## 5. Convención Oficial de Anclas Semánticas (`@sdd`) y Responsabilidad

Para garantizar trazabilidad 100% determinista sin depender de AST específicos de un lenguaje, el arnés adopta una sintaxis única agnóstica de lenguaje basada en comentarios:

- **Lenguajes con `//` (TS, JS, Dart, Go, Rust, Java, C#, Kotlin, Swift):**
  - `// @sdd BR-01`
  - `// @sdd CT-01`
- **Lenguajes con `#` (Python, YAML, Shell, TOML):**
  - `# @sdd BR-01`
  - `# @sdd CT-01`
- **Ámbito explícito (si hay ambigüedad o referencia cruzada entre módulos):**
  - `// @sdd MOD-<slug>:BR-01` o `# @sdd MOD-<slug>:CT-01`

### Reglas de cobertura
- **Cobertura total:** Se deben anclar **todas** las reglas de negocio `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y **todos** los contratos públicos `CT-*` del módulo en el código que los implementa.
- **Cero ruido:** Prohibido colocar anclas `@sdd` en boilerplate, imports o código sin regla ni contrato asociado.
- **Prohibido agrupar rangos:** En los módulos `modules/*.md`, cada regla `BR-*` debe declararse individualmente con su severidad (`[CRITICAL]`, `[WARNING]`, `[INFO]`). Está prohibido agrupar rangos como `BR-001..010`.

### Responsabilidad explícita
- `sync-sdd` **no** inserta ni modifica comentarios `@sdd` automáticamente en el código fuente.
- Es **responsabilidad del agente o desarrollador** colocar, mantener y eliminar (al deprecar) las anclas `@sdd` en el código que implementa cada regla o contrato.
- `sync-sdd` audita de forma determinista ambas direcciones (`Código → Spec` y `Spec → Código`).

---

## 6. Taxonomía de Directorios

```text
.ai-harness/sdd/
├── modules/                        # Verdad viva consolidada (Living Specs por capacidad)
│   ├── README.md                   # Catálogo de módulos
│   ├── core.md                     # Contratos transversales (MOD-core)
│   ├── <nombre>-engine.md          # Motores, FSMs y estado (MOD-<nombre>-engine)
│   └── ...                         # Módulos del dominio
├── changes/                        # Propuestas activas (en revisión o implementación)
│   └── [YYYY-MM]-[slug]/
│       ├── proposal.md             # Delta de cambio (+ / ~ / -) e impacto en @sdd
│       └── tasks.md                # Checklist de tareas e hitos de anclaje
├── archive/                        # Histórico de cambios consolidados
│   └── [YYYY-MM]-[slug]/           # Propuestas implementadas (inmutables)
└── templates/                      # Plantillas canónicas
    ├── module.template.md
    ├── proposal.template.md
    └── tasks.template.md
```

---

## 7. Estructura de un Módulo Vivo (`modules/<modulo>.md`)

Cada módulo agrupa en un único documento todo lo relativo a una capacidad, con 5 secciones canónicas obligatorias:
1. **Propósito y Responsabilidades:** Lo que hace, lo que NO hace (fronteras explícitas) y dependencias explícitas con otros `MOD-*`.
2. **Contratos y Tipos Públicos (`CT-*`):** Firmas fieles a los tipos/interfaces reales en código e invariantes por contrato.
3. **Reglas de Negocio e Invariantes (`BR-*`):** Reglas individuales con severidad (`[CRITICAL]`, `[WARNING]`, `[INFO]`), sin rangos agrupados.
4. **Flujos y Procesos Clave:** Secuencias y transiciones de estado del módulo.
5. **Mapa de Implementación:** Tabla con la correspondencia exacta entre contratos/flujos, símbolos de código reales, rutas en disco y pruebas unitarias.

---

## 8. Auditoría Determinista (`sync-sdd`)

El runner `python .ai-harness/skills/sync-sdd/runner.py` audita bidireccionalmente:
- **Hashes (`spec` y `código`):** SHA-256 de cada `modules/*.md` y de su `target_path` completo (archivo o directorio recursivo) contra `memory/sync-state.json`.
- **Mapa de Implementación:** Verifica que cada `Ruta en Disco` existe realmente (y en `--strict`, que los símbolos declarados existen en el archivo).
- **Anclas `Código → Spec` (`SDD-ORPHAN-ANCHOR`):** Detecta comentarios `@sdd` en el código cuyo ID no existe en su módulo correspondiente.
- **Anclas `Spec → Código` (`SDD-UNANCHORED-SPEC`):** Detecta reglas `BR-*` o contratos `CT-*` del módulo que carecen de ancla `@sdd` en el código de `target_path`.
- **Cambios en curso (`changes/`):** Verifica que no quedan tareas `[ ]` pendientes antes de cerrar la entrega.
