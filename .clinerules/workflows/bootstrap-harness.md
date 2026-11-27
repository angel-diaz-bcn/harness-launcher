# Workflow — Inicialización y adaptación del arnés (*bootstrap*)

## Propósito

Inicializa o adapta todo el arnés para un nuevo proyecto a partir de documentación previa en `.ai-harness/input/`, del análisis del código existente o mediante entrevista guiada asistida por el modelo de IA.

---

## Protocolo asistido por modelo de IA (recomendado)

Cuando el agente de IA colabora con el usuario para montar el arnés:

1. **Paso 1: ingesta del dominio real**
   - El agente lee la documentación depositada en `.ai-harness/input/` (o le pide al usuario una breve explicación del producto).
   - Extrae:
     - Nombre y propuesta de valor.
     - Stack tecnológico real (`Python`, `Node/TypeScript`, `Flutter/Dart`, `Go`).
     - Arquetipo: `GUI_APP`, `BACKEND_API`, `CLI_TOOL`, `LIBRARY`.
     - Features/módulos reales del negocio (ej. `auth`, `catalog`, `orders`).
     - Identidad visual / tokens reales (si existen) o especificación de que no aplica UI.

2. **Paso 2: generación del manifiesto enriquecido**
   - En lugar de forzar preguntas rígidas por terminal, la IA redacta un archivo de manifiesto canónico en `.ai-harness/input/manifest.yaml` con toda la información técnica real.

3. **Paso 3: compilación inicial del andamiaje (*scaffolding*)**
   - El agente lanza la generación automática:
   ```bash
   python .ai-harness/skills/bootstrap-harness/runner.py --manifest .ai-harness/input/manifest.yaml
   ```
   - El compilador genera la estructura completa del arnés, scopes, andamiaje de diseño y configuración estructural.

4. **Paso 4: adaptación semántica profunda (obligatorio para el agente de IA)**
   - **Regla de oro:** las plantillas generadas por el compilador sirven **únicamente como estructura y referencia de calidad** para evitar archivos incompletos o mal formateados. **El agente de IA debe modificar y adaptar totalmente los ficheros generados para incorporar todo el contenido real del proyecto** depositado en `.ai-harness/input/`:
     - **`context/project_overview.md` y `architecture_rules.md`:** incorporar las reglas de arquitectura reales del PRD (invariantes, FSMs, topes de coste, *kill switches*, fronteras de capas, integraciones y persistencia).
     - **`context/security_privacy.md` y `platform_matrix.md`:** detallar las políticas de seguridad, secretos y las plataformas y entornos reales.
     - **`context/glossary.md`:** incorporar el vocabulario y términos del dominio del PRD en la sección correspondiente.
     - **`design-system/` (si el producto tiene UI):** reescribir `03-layout.md` (filosofía de layout real, densidad por píxel, streaming/SSE si aplica), `04-components.md` (inventario de componentes visuales reales del PRD) y `05-pages.md` (blueprint exacto de las páginas/pantallas del producto, ej. grid de 4 cuadrantes).
     - **`memory/failure_modes.md` y `ADR-0001` a `ADR-0003`:** personalizar los modos de fallo y decisiones técnicas según el stack y la lógica de negocio real.
     - **`sdd/modules/*.md`:** completar requerimientos (`FR-*`), tipos y contratos funcionales según la especificación del negocio.
   - **Cero plantillas vacías:** el bootstrap no se considera completado si los documentos contienen descripciones esquemáticas o componentes genéricos no pertenecientes al producto.

5. **Paso 5: verificación inmediata con *quality gates***
   - El agente ejecuta las puertas de calidad:
   ```bash
   python .ai-harness/skills/harness-validator/runner.py
   python .ai-harness/skills/preflight/runner.py
   python .ai-harness/skills/sync-sdd/runner.py
   ```
   - Todas las puertas deben devolver código de salida `0` (`PASSED`).

---

## Modo manual interactivo (terminal)

Para desarrolladores que prefieran responder manualmente por consola:
```bash
python .ai-harness/skills/bootstrap-harness/runner.py --interactive
```

---

## Reglas de gobernanza

- **Cero invención:** prohibido inventar colores, tipografías o paquetes que no hayan sido proporcionados por el usuario o extraídos del PRD.
- **SDD-First:** las specs semilla iniciales se generan con todas las secciones de las plantillas canónicas completas.
- **AGENTS.md:** se mantiene estrictamente como router sin reglas de negocio embebidas.
- **Git push:** solo se publica bajo instrucción explícita del usuario.
