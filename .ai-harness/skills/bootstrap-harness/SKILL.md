---
name: bootstrap-harness
description: Inicializa y personaliza todo el arnés de desarrollo asistido por IA para un nuevo proyecto a partir de documentación previa depositada en .ai-harness/input/, análisis del codebase o mediante asistencia del modelo de IA.
---

# Bootstrap Harness Skill

Inicializa y personaliza todo el arnés de desarrollo asistido por IA para un nuevo proyecto a partir de documentación previa depositada en `.ai-harness/input/` o mediante asistencia directa del modelo de IA.

## Comandos

```bash
# Modo manifiesto (recomendado para agentes de IA)
python .ai-harness/skills/bootstrap-harness/runner.py --manifest .ai-harness/input/manifest.yaml

# Modo interactivo por consola (para humanos)
python .ai-harness/skills/bootstrap-harness/runner.py --interactive

# Modo simulación
python .ai-harness/skills/bootstrap-harness/runner.py --interactive --dry-run
```

## Protocolo obligatorio para agentes de IA

1. **Ingesta:** analizar los documentos depositados en `.ai-harness/input/` (PRD, brief, arquitectura).
2. **Scaffolding:** generar el manifiesto y ejecutar el runner para crear la estructura base del arnés.
3. **Adaptación semántica profunda (obligatorio):**
   Las plantillas generadas por el runner sirven **únicamente como referencia estructural** para no dejar archivos incompletos o mal formateados. **El agente de IA debe modificar y adaptar totalmente los ficheros generados para volcar toda la riqueza del proyecto real**:
   - `context/project_overview.md` y `architecture_rules.md`: incorporar reglas reales del PRD (invariantes, FSMs, topes presupuestarios, *kill switches*, fronteras de capas y servicios).
   - `context/security_privacy.md` y `platform_matrix.md`: políticas de seguridad, gestión de tokens, plataformas y entornos reales.
   - `context/glossary.md`: glosario de términos del dominio extraídos del PRD.
   - `design-system/` (si el producto tiene UI): reescribir `03-layout.md` (filosofía de layout real, alta densidad por píxel), `04-components.md` (componentes visuales reales) y `05-pages.md` (blueprint real de las páginas/pantallas del producto).
   - `memory/failure_modes.md` y `decisions/`: modos de fallo específicos del stack y ADRs técnicos.
   - `sdd/modules/*.md`: identificar tanto features/dominios como **módulos core/motores/stores** (`MOD-<nombre>-engine.md`), leyendo los tipos/interfaces y rutas reales del proyecto (nunca inventando nombres), definiendo reglas `BR-*` individuales con severidad (`CRITICAL`, `WARNING`, `INFO`) y exigiendo anclas `@sdd` en código para **todas** las reglas `BR-*` y contratos `CT-*`.
4. **Verificación y línea base:** ejecutar `harness-validator`, `preflight`, `sync-sdd --check` y registrar la línea base inicial con `python .ai-harness/skills/sync-sdd/runner.py --baseline`.
