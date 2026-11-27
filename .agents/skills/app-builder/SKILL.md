---
name: app-builder
description: Construye la aplicación end-to-end sobre el chasis configurado por bootstrap-harness siguiendo SDD-First absoluto, OpenSpec + Spec Anchor (@sdd), TDD y puertas deterministas multi-stack.
---

# App Builder Skill

Construye la aplicación end-to-end sobre el chasis configurado por `bootstrap-harness`, orquestando OpenSpec (`propose-change` → `consolidate-change`), anclas `@sdd`, TDD y las puertas deterministas del arnés.

---

## Reglas no negociables y espíritu crítico

1. **SDD-First absoluto (regla #1):**
   - Prohibido escribir o modificar código sin una propuesta previa en `.ai-harness/sdd/changes/` (`propose-change`) consolidada en `.ai-harness/sdd/modules/` (`consolidate-change`).
   - Aplica **siempre**, tanto si hay una propuesta previa como si el usuario pide la construcción desde el chat.
2. **Verdad viva (`modules/` vs `input/`):**
   - La verdad viva del proyecto reside en `.ai-harness/context/`, `.ai-harness/scopes/` y `.ai-harness/sdd/modules/*.md` (incluyendo motores/stores `MOD-*-engine.md`).
   - `.ai-harness/input/` es **únicamente semilla histórica** post-bootstrap; nunca sustituye a `sdd/modules/`.
3. **Protocolo de parada temprana (*early stop* — cero invención):**
   - Si detectas contratos incompletos, tokens `PROVISIONAL` sin confirmar, fórmulas ambiguas o discrepancias entre `context/`, `design-system/` y `modules/`, **detén la implementación** y expón al usuario:
     - El conflicto exacto (archivo y sección).
     - El impacto funcional.
     - Dos alternativas concretas para que el usuario decida.

---

## Fases de ejecución

### Fase 0: registro SDD-First y validación inicial
- Verifica que existen los módulos vivos en `.ai-harness/sdd/modules/` para todas las capacidades y motores (`MOD-*-engine`).
- Si falta un módulo o hay que añadir/modificar requisitos, registra la propuesta con `propose-change` y consolídala con `consolidate-change` antes de tocar código.
- Ejecuta `python .ai-harness/skills/app-builder/runner.py --phase 1`.

### Fase 1: contratos, tokens y guardarraíles
- Contrasta los tipos de entrada/salida y reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) en `.ai-harness/sdd/modules/*.md`.
- Si el producto tiene UI (`design-system/tokens.json` con `has_ui: true`), confirma que no está en estado `PROVISIONAL` sin aprobar y verifica paridad `ui.tokens_json` ↔ `ui.tokens_source`.
- Ejecuta `python .ai-harness/skills/preflight/runner.py`.

### Fase 2: núcleo lógico y pruebas unitarias (TDD)
- Implementa la lógica pura del dominio/motor de forma determinista y desacoplada de UI/red.
- **Trazabilidad Spec Anchor (`@sdd`):** coloca comentarios `// @sdd BR-XX` / `// @sdd CT-XX` (o `# @sdd ...` en Python) junto a la función, condicional o interfaz que implementa **cada** regla `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contrato `CT-*` (prohibido el *anchor stuffing* en cabecera).
- Escribe las pruebas unitarias reales en las rutas declaradas en la columna `Pruebas unitarias` del `Mapa de implementación`.
- **Gate 1 (obligatorio):** ejecuta la suite de tests configurada en `harness.config.yaml` (`project.test_command` / `preflight`). No pases a UI hasta tener 100% verde.

### Fase 3: interfaz de usuario / adaptadores de entrada
- Si el producto tiene UI, implementa vistas y componentes `DS-*` consumiendo exclusivamente tokens de `design-system/tokens.json` (cero `#HEX` literales) y cumpliendo la **Especificación funcional de UI** de `modules/*.md` (menús, botoneras, modales, estados `loading`/`empty`/`error`, accesibilidad WCAG AA / foco).
- Si es backend/CLI, implementa adaptadores de entrada cumpliendo contratos `CT-*` y respuestas tipadas.
- Añade las anclas `@sdd` correspondientes y actualiza el `Mapa de implementación` con rutas exactas de archivos (nunca carpetas) y tests reales.

### Fase 4: verificación integral, Spec Anchor y cierre
- **Gate 2 (final):** ejecuta `python .ai-harness/skills/app-builder/runner.py` (que valida `harness-validator --strict`, `preflight` y `sync-sdd --check --strict`).
- Verifica también `python .ai-harness/skills/harness-status/runner.py` (100% `SALUDABLE`).
- Tras consolidar y verificar todo en verde, actualiza la línea base con `python .ai-harness/skills/sync-sdd/runner.py --baseline`.
- Publica en Git únicamente si el usuario lo solicita explícitamente (`/git-publish`).
