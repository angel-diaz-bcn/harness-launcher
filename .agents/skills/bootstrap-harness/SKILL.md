---
name: bootstrap-harness
description: Inicializa y personaliza todo el arnés de desarrollo asistido por IA para un nuevo proyecto a partir de documentación previa depositada en .ai-harness/input/, análisis del codebase o mediante asistencia del modelo de IA.
---

# Bootstrap Harness

Inicializa y personaliza todo el arnés de desarrollo asistido por IA para un nuevo proyecto a partir de documentación previa (`.ai-harness/input/`), análisis del codebase existente o asistencia directa del modelo de IA.

## Propósito

Transforma la plantilla neutra en un entorno gobernado de ingeniería adaptado al producto real, generando de forma atómica:
- Configuración estructural (`harness.config.yaml`).
- Orquestador de agentes estricto sin reglas de negocio (`AGENTS.md`).
- Presentación y setup del producto real (`README.md`).
- Exclusiones específicas del stack tecnológico (`.gitignore` y `.aiignore`).
- Los 12 documentos normativos de contexto en `.ai-harness/context/` (adaptados a GUI, Backend API o CLI).
- Scopes funcionales de escritura en `.ai-harness/scopes/` según los módulos del negocio real.
- Semilla de memoria preventiva en `.ai-harness/memory/failure_modes.md` y `ADR-0001` a `ADR-0003`.
- Sistema de diseño completo (6 documentos + `tokens.json`, solo si el producto incluye interfaz gráfica).
- Semilla canónica SDD OpenSpec + Spec Anchor (`sdd/modules/*.md` y propuesta inicial en `sdd/archive/`).
- Skills documentadas en `.agents/skills/` y workflows en `.clinerules/workflows/`.

## Modos de ejecución

### 1. Modo asistido por IA (recomendado para agentes)
Cuando trabajas con un modelo de IA (Antigravity, Cline, Roo-Code):
1. **Ingesta:** depositar el PRD, brief o arquitectura previa en `.ai-harness/input/` (o explicárselo a la IA en el chat).
2. **Análisis:** el agente analiza el dominio, deduce los módulos reales (`scopes`), el stack y las políticas de persistencia/privacidad.
3. **Manifiesto:** el agente redacta un manifiesto estructurado (`manifest.yaml`) en `.ai-harness/input/`.
4. **Scaffolding inicial:** el agente ejecuta:
   ```bash
   python .ai-harness/skills/bootstrap-harness/runner.py --manifest .ai-harness/input/manifest.yaml
   ```
5. **Adaptación semántica profunda (obligatorio):**
   Las plantillas generadas por el runner sirven **únicamente como referencia estructural** para no dejar archivos incompletos. **El agente de IA debe modificar y adaptar totalmente los ficheros generados para volcar toda la riqueza del proyecto real**:
   - `context/project_overview.md` y `architecture_rules.md`: reglas reales del PRD (invariantes, FSMs, topes de coste, *kill switches*, fronteras de capas y servicios).
   - `context/security_privacy.md` y `platform_matrix.md`: políticas de seguridad, tokens, plataformas y entornos reales.
   - `context/glossary.md`: términos de negocio del PRD.
   - `design-system/` (si el producto tiene UI): reescribir `03-layout.md` (alta densidad, layout real), `04-components.md` (componentes visuales reales) y `05-pages.md` (blueprint real de las páginas/pantallas del producto).
   - `memory/failure_modes.md` y `ADR-0001` a `ADR-0003`: modos de fallo y decisiones técnicas reales.
   - `sdd/modules/*.md`: identificar tanto features/dominios como **módulos core/motores/stores** (`MOD-<nombre>-engine.md`), leyendo los tipos/interfaces y rutas reales del codebase/PRD (nunca inventando símbolos), definiendo `BR-*` individuales con severidad (`CRITICAL`, `WARNING`, `INFO`) y anclando en código **todas** las reglas `BR-*` y contratos `CT-*` con `@sdd`.
6. **Verificación y línea base:** ejecutar `harness-validator`, `preflight`, `sync-sdd --check` y registrar la línea base inicial con `python .ai-harness/skills/sync-sdd/runner.py --baseline`.

### 2. Modo interactivo por consola
Para desarrolladores humanos respondiendo pregunta por pregunta en terminal:
```bash
python .ai-harness/skills/bootstrap-harness/runner.py --interactive
```

### 3. Modo simulación (*dry-run*)
Prueba la generación sin escribir archivos en disco:
```bash
python .ai-harness/skills/bootstrap-harness/runner.py --interactive --dry-run
```

## Protocolo de gobernanza

- **Cero plantillas vacías:** las plantillas sirven de referencia estructural; el agente debe sustituir los esquemas genéricos por el contenido real del proyecto.
- **Sin valores inventados:** toda regla, color o invariante proviene del PRD o de la confirmación del usuario.
- **Verificación completa:** al concluir, las puertas de enlace (`harness-validator`, `preflight`, `sync-sdd`) deben pasar 100% limpias.
