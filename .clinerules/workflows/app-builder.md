# Workflow — Construcción End-to-End de la Aplicación (App Builder)

## Propósito

Construir la aplicación end-to-end sobre el chasis configurado por `bootstrap-harness`, orquestando contratos, guardrails, pruebas unitarias TDD y validaciones antes del cierre en producción.

---

## Criterios de Gobierno y Espíritu Crítico

1. **Inspección de Origen (`input/` vs Arnés):**
   - Cruza la documentación original depositada en `.ai-harness/input/` (especificación/PRD del proyecto) contra los módulos y scopes del arnés.
   - Prohibido inventar tipos, omitir campos o asumir fórmulas ambiguas.
2. **Protocolo de Parada Temprana (Early Stop):**
   - Ante cualquier inconsistencia en cálculo o experiencia de usuario, detente y expón al operador:
     - Conflicto exacto (archivos y referencias).
     - Impacto funcional.
     - 2 alternativas de resolución.
3. **Consumo de Herramientas Internas:**
   - Valida en cada fase con los runners del arnés (`harness-validator`, `preflight`, `sync-sdd`).

---

## Fases y Gates Obligatorios

### Fase 1: Verificación de Contratos y Guardrails
- Validar tipos de entrada/salida (magnitudes monetarias/numéricas manejadas como `number` en lógica).
- Comprobar tokens de diseño y variables de estilo.
- Ejecutar preflight del arnés (`python .ai-harness/skills/preflight/runner.py`).

### Fase 2: Núcleo Lógico y TDD
- Función pura, determinista y precisa para el motor de cálculo.
- Batería de pruebas unitarias exhaustiva (casos base, límites y errores).
- **GATE 1:** `npm test` al 100% en verde antes de programar componentes de UI.

### Fase 3: Interfaz de Usuario y Conversión
- Formulario reactivo (`onChange` / `onInput`) con validación accesible.
- Presentación jerárquica de resultados (fuentes monoespaciadas para números, copia al portapapeles).
- Disparador de conversión/monetización visible.
- Bloque estructurado e interactivo de FAQs.

### Fase 4: Verificación Integral y Cierre
- Metadatos, SEO, marcado semántico y manifiesto.
- Linters y análisis de arquitectura.
- **GATE 2:**
  - `npm test` en verde.
  - `npm run build` sin errores ni warnings.
  - Cero llamadas a red no autorizadas.
  - `python .ai-harness/skills/preflight/runner.py` aprobado.
- Comando de verificación: `npm run preview`.

