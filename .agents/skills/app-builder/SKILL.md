---
name: app-builder
description: Construye la aplicación end-to-end sobre el chasis configurado por bootstrap-harness, orquestando las herramientas de control del arnés (guardrails, tests, linters) para garantizar una entrega en producción libre de errores y fiel a los requisitos.
---

# App Builder Skill

Construye la aplicación end-to-end sobre el chasis configurado por `bootstrap-harness`, orquestando las herramientas de control del propio arnés (guardrails, tests, linters) para garantizar una entrega en producción libre de errores y fiel a los requisitos.

---

## Criterio de Gobierno y Espíritu Crítico

1. **Inspección de Origen (`input/` vs Arnés):**
   - Cruza la información del arnés adaptado contra los documentos originales depositados en `.ai-harness/input/` (especificación del producto / PRD particular del proyecto actual).
   - Si detectas discrepancias de tipos, campos faltantes en fórmulas o ambigüedades funcionales, **no inventes ni asumas**.
2. **Protocolo de Parada Temprana (Early Stop):**
   - Ante cualquier incoherencia que afecte al cálculo o a la experiencia de usuario, detén la ejecución y expón al operador:
     - El conflicto detectado con archivos y referencias exactas.
     - El impacto funcional.
     - Dos alternativas de resolución para decisión del operador.
3. **Consumo Dinámico de Herramientas Internas y Spec Anchor:**
   - Inspecciona el entorno del arnés y los módulos vivos en `.ai-harness/sdd/modules/` (incluyendo `MOD-*-engine.md` para motores, stores o FSMs).
   - Debes ejecutar `harness-validator`, `preflight` y `sync-sdd` (`--check` y `--baseline`) en sus respectivas fases antes de dar por buena cada etapa.

---

## Fases de Ejecución

### FASE 1: Verificación de Contratos y Guardrails
- Verifica los tipos de entrada y salida del dominio derivados de la documentación en `.ai-harness/input/` y contrastados con los contratos `CT-*` de `.ai-harness/sdd/modules/*.md`.
  - Invariante: las magnitudes numéricas y monetarias de salida deben manejarse como `number` en la capa lógica.
- Comprueba la coherencia de los tokens visuales y variables de estilo.
- Ejecuta los guardrails de validación contractual disponibles en el arnés (`python .ai-harness/skills/preflight/runner.py`). No avances si algún guardrail emite alertas críticas.

### FASE 2: Núcleo Lógico y Pruebas Unitarias (TDD)
- Implementa la lógica de cálculo en una función pura:
  - Determinista, sin llamadas a red ni dependencias temporales externas no parametrizadas.
  - La precisión matemática se conserva internamente; el formateo visual a dos decimales corresponde a la capa de presentación.
- **Trazabilidad Spec Anchor (`@sdd`):** Coloca comentarios `// @sdd BR-XX` o `# @sdd BR-XX` (y `@sdd CT-XX`) en el código que implementa **todas** las reglas `BR-*` (`CRITICAL`, `WARNING`, `INFO`) y contratos `CT-*` del módulo correspondiente (sin anclar boilerplate ni imports).
- Genera o actualiza la batería de pruebas unitarias cubriendo casos estándar, casos límite y entradas no válidas.
- **GATE 1 (Obligatorio):** Ejecuta la suite de pruebas del arnés (`npm test`). No se construirá interfaz de usuario hasta que el núcleo pase los tests al 100%.

### FASE 3: Interfaz de Usuario y Conversión
- **Formulario Reactivo:**
  - Recálculo inmediato ante cambios de entrada (`onChange` / `onInput`).
  - Validación de campos con retroalimentación visual accesible.
- **Trazabilidad UI (`@sdd`):** Ancla con `@sdd` las reglas `BR-UI-*` y contratos `CT-*` implementados en la capa de interfaz y actualiza el `Mapa de Implementación` en `.ai-harness/sdd/modules/*.md` con las rutas y símbolos reales.
- **Presentación de Resultados:**
  - Desglose jerárquico claro entre cifras principales y conceptos secundarios.
  - Tipografía monoespaciada para valores numéricos y formato monetario estandarizado.
  - Acción de copiar resumen al portapapeles con confirmación visual.
- **Acción Comercial / Monetización:**
  - Ubicación visible del disparador principal de conversión especificado en los requisitos.
- **Información Complementaria:**
  - Sección estructurada de preguntas frecuentes accesible e interactiva.

### FASE 4: Verificación Integral y Cierre
- Revisa metadatos, SEO, marcado estructurado y manifiesto web.
- Ejecuta los linters y validadores de arquitectura disponibles en el arnés.
- **GATE 2 (Final):**
  - Todas las pruebas en verde (`npm test`).
  - Compilación a producción limpia y sin advertencias (`npm run build`).
  - Cero llamadas a red no autorizadas en el cálculo base.
  - Validación estructural aprobada (`python .ai-harness/skills/harness-validator/runner.py --strict`).
  - Validación de preflight aprobada (`python .ai-harness/skills/preflight/runner.py`).
  - Trazabilidad bidireccional `spec ↔ código` verificada (`python .ai-harness/skills/sync-sdd/runner.py --check` sin anclas huérfanas ni rutas rotas, seguida de `python .ai-harness/skills/sync-sdd/runner.py --baseline`).
- Reporta un resumen conciso con los criterios validados y el comando de vista previa local (`npm run preview`).

