# 08 — Skills y validadores

## Qué es

Las skills son el mecanismo por el que el arnés **deja de ser documentación y
pasa a ser verificación**. Cada skill es un comando determinista con manifiesto,
runner, salida interpretable y documentación.

## Por qué existe

Un arnés solo de Markdown se degrada: nadie lo lee, nadie lo actualiza y las
reglas se contradicen. Las skills dan tres garantías:

1. **Ejecutables:** la regla se comprueba con un comando, no con buena voluntad.
2. **Deterministas:** mismo repositorio, mismo resultado.
3. **Acotadas:** cada skill hace una cosa y devuelve un estado claro.

## Archivos implicados

```
.ai-harness/skills/
├── registry.yaml                 # Inventario canónico
├── harness_config.py             # Carga de configuración y guard de dependencias
├── pre-commit-hook.py            # Guard opcional de commit
└── <skill>/
    ├── skill.yaml                # Manifiesto
    ├── models.py                 # Tipos de resultado (pydantic)
    ├── runner.py                 # CLI
    └── checks/                   # Checks internos
        └── profiles/             # Checks de perfil (opcional)

.agents/skills/<skill>/SKILL.md   # Documentación de uso
```

## Mecánica interna

### Las cinco piezas de una skill

| Pieza | Función | Sin ella |
|---|---|---|
| `skill.yaml` | Declara nombre, versión, entradas, salidas y comando | La skill no es descubrible |
| `runner.py` | Ejecuta y devuelve código de salida | No hay automatización |
| `models.py` | Tipa el resultado y la serialización | La salida es texto libre |
| `checks/` | Divide la lógica por regla | El runner se vuelve inmantenible |
| `SKILL.md` | Explica uso, parámetros y reglas | Nadie sabe invocarla |

Y una sexta, fuera de la carpeta: la entrada en `registry.yaml`. Una skill sin
registro no existe para el arnés.

### Configuración compartida

`harness_config.py` centraliza:

- resolver la ruta de `harness.config.yaml` subiendo desde la raíz;
- fusionar valores por defecto;
- verificar dependencias con un mensaje accionable antes de importar pydantic.

Regla de diseño: **un check nunca hardcodea listas**. Si un check necesita
nombres de contextos, prefijos, features o tokens prohibidos, los lee de la
configuración.

### Cómo se adaptan las skills al crear un proyecto (`bootstrap-harness`)

Al inicializar un proyecto con `bootstrap-harness`, **no se reescribe el código Python de los runners**: estos se mantienen intactos y se adaptan al producto mediante **dos mecanismos complementarios**:

1. **Adaptación dinámica vía `harness.config.yaml` (en tiempo de ejecución):**
   - `preflight`: adapta qué linters/tests ejecuta (`00_code_quality.py` detecta `pubspec.yaml`, `package.json`, `pyproject.toml`, `go.mod` y lee `project.test_command`), qué fronteras de features vigila (`architecture.features`, `forbidden_by_feature`, `exclusive_import_paths`, `framework_free_features`, `persistence_feature`), qué paquetes prohíbe (`architecture.forbidden_packages`), qué archivos compara para paridad de tokens (`ui.tokens_json`, `ui.tokens_source`) y si activa checks de perfil (`invariants.profile`).
   - `harness-validator`: adapta qué contextos (`context.required`), scopes (`scopes.required`, `path_roots`, `forbidden_paths`), términos heredados (`legacy_terms`) y mínimos de memoria (`memory.min_failure_modes`) exige.
   - `sync-sdd`: lee `sdd.implementation_map_heading` y `sdd.require_all_anchors`.
   - `launch-app`: lee `project.stack` y `project.launch_command` (flujo nativo de dispositivos/emuladores en Flutter, o comando directo en Python/Node/Go).
   - `git-publish`: lee `sdd.strict_sdd_first` y detecta el remoto (`gitlab.com` → Merge Request; `github.com` → Pull Request).
   - `app-builder`: lee `project.name`, `project.stack`, `project.test_command` y `sdd.strict_sdd_first`.
2. **Regeneración de documentación, workflows y registro (`SkillsGenerator`):**
   - `.agents/skills/*/SKILL.md`, `.clinerules/rules.md` y `.clinerules/workflows/*.md` se generan personalizados con el nombre del producto, stack, comandos reales y proveedor Git.
   - `.ai-harness/skills/registry.yaml` se regenera con las 9 skills operativas del proyecto destino.

### Contrato de salida

| Campo | Significado |
|---|---|
| `PASSED` | No hay violaciones |
| `WARNING` | Aviso no bloqueante (por ejemplo, check no aplicable) |
| `FAILED` | Violación que bloquea el cierre |
| exit 0 | Sin fallos (o solo warnings) |
| exit 1 | Hay fallos |
| exit 2 | Faltan dependencias del tooling |

Los tres códigos son distintos a propósito: un fallo de entorno no es un fallo
de código.

### Cómo añadir un check

1. Crear `checks/NN_nombre.py` con una función `run(scope_path, strict)`.
2. Devolver un `CheckResult` con `check_name`, `status` y `violations`.
3. Leer todo lo configurable de `harness_config`.
4. Registrar el check en `CATALOG` del runner.
5. Añadir la regla a la documentación: `SKILL.md` y este documento.
6. Verificar que un repositorio sin proyecto devuelve `WARNING`, no `FAILED`.

## Qué valida el arnés

`check_skills` aplica:

| Regla | Qué detecta |
|---|---|
| `SKILL-MISSING-FILE` | Falta `skill.yaml` o `runner.py` |
| `SKILL-MISSING-DOC` | Falta `SKILL.md` en `.agents/skills/` |
| `SKILL-UNREGISTERED` | Skill sin entrada en `registry.yaml` |
| `SKILL-REGISTRY-ORPHAN` | Entrada de registro sin carpeta |
| `SKILL-RUNNER-NO-ENTRYPOINT` | Runner sin `main()` ni `__main__` |
| `SKILL-RUNNER-SYNTAX` | Runner con error de sintaxis |
| `SKILL-COMMAND-MISSING` | El comando del manifiesto apunta a un archivo inexistente |

## Qué rompe si falta

- Las reglas se convierten en recomendaciones.
- Aparecen skills documentadas que nadie puede ejecutar.
- Cada persona valida a mano cosas distintas.
- El agente declara éxito sin evidencia.

## Anti-patrón

Un runner que imprime "OK" sin comprobar nada:

```python
print("✔ Todo correcto")
```

Es peor que no tener skill: genera confianza falsa y desactiva la revisión
humana. Un validador debe poder fallar.

## Catálogo completo de skills

El repositorio cuenta con **10 skills ejecutables** registradas en `.ai-harness/skills/registry.yaml`. Todas comparten el mismo contrato de salida (`exit 0`, `1`, `2`), pero cada una cumple un papel distinto en el ciclo de vida:

### Vista rápida

| Skill | Propósito principal | Cuándo se ejecuta |
|---|---|---|
| `bootstrap-harness` | Inicializa y adapta el arnés a un proyecto nuevo | Una vez al arrancar el proyecto |
| `harness-validator` | Audita la integridad estructural del propio arnés | Antes de cerrar cualquier cambio |
| `preflight` | Audita la calidad del código fuente, arquitectura, contratos y tokens | Antes de cerrar cambios de producto |
| `sync-sdd` | Sensor bidireccional **OpenSpec + Spec Anchor** (`spec ↔ código`) | Tras consolidar, implementar o en cierre |
| `harness-status` | Panel único de salud (une las 3 puertas + métricas `@sdd`) | En cualquier momento / antes de entregar |
| `propose-change` | Crea una propuesta aislada (delta) en `changes/` (admite `--bugfix --repro` para exigir reproducción en rojo) | Antes de tocar código (Regla #1 SDD-First) |
| `consolidate-change` | Aplica el cambio aprobado en `modules/` y archiva en `archive/` | Tras aprobar la propuesta |
| `app-builder` | Orquesta la construcción end-to-end por fases (SDD-First + TDD + gates) | Al construir una app o feature completa |
| `launch-app` | Arranca la aplicación según el stack de `harness.config.yaml` | Para probar o previsualizar en local |
| `git-publish` | Hace `add`, `commit` y `push` tras pasar todas las puertas | Solo bajo petición explícita del usuario |
| `diff-review` | Empaqueta `git diff` + `proposal.md` activo para revisión adversaria aislada | Opcional bajo demanda antes de consolidar |

---

### Detalle de cada skill (qué hace, qué revisa, cómo funciona y cuándo falla)

1. **`bootstrap-harness`** (`python .ai-harness/skills/bootstrap-harness/runner.py`)
   - **Para qué sirve:** Transforma el launcher genérico en un arnés adaptado a tu producto real.
   - **Cómo funciona:** Escanea `.ai-harness/input/` (y `src/`/`lib/` si ya hay código), entrevista al usuario o lee `manifest.yaml`, y genera `harness.config.yaml`, los 12 `context/`, `scopes/`, `design-system/`, `memory/`, `sdd/`, `.agents/`, `.clinerules/`, `AGENTS.md` y el sello histórico `input/README.md`.
   - **Cuándo falla (`exit 1`):** Si el manifiesto es inválido (Pydantic) o si el arnés recién generado no supera `harness-validator`.

2. **`harness-validator`** (`python .ai-harness/skills/harness-validator/runner.py --strict`)
   - **Para qué sirve:** Audita que el **arnés normativo** está completo, coherente y sin restos de plantillas.
   - **Qué revisa:**
     - `check_context`: existencia y contenido mínimo de los 12 `context/`, `scopes/` y referencias en `AGENTS.md`, sin `TODO`/`TBD`/`FIXME` ni `legacy_terms`.
     - `check_memory`: mínimo de modos de fallo (`FM-*`), ADRs y `ephemeral_feedback/`.
     - `check_sdd`: las 4 carpetas OpenSpec, 3 plantillas, cabecera YAML (`MOD-*`, `target_path`/`target_paths`, `version`, `last_updated`), 5 secciones canónicas, prohibición de rangos `BR-001..010` y propuestas válidas en `changes/`.
     - `check_skills`: paridad 1:1 entre carpetas de `.ai-harness/skills/`, `skill.yaml`, `runner.py`, `.agents/skills/*/SKILL.md` y `registry.yaml`.
   - **Cuándo falla (`exit 1`):** Falta un documento obligatorio, hay marcadores sin rellenar, rangos agrupados o una skill mal registrada.

3. **`preflight`** (`python .ai-harness/skills/preflight/runner.py`)
   - **Para qué sirve:** Audita el **código fuente del producto** (no las specs) y guarda la traza de fallos en `memory/ephemeral_feedback/last_failure.md`.
   - **Qué revisa:**
     - `00_code_quality`: ejecuta linters/tests reales según stack (`dart format`/`flutter analyze`, `npm run typecheck/lint/test`, `ruff`/`pytest`, `go vet`/`go test`).
     - `01_architecture`: aislamiento entre features, imports exclusivos y propiedad de persistencia.
     - `02_contracts`: inmutabilidad en capas de dominio/contratos/servicios, prohibición de `any`/`dynamic`, bloques `catch` vacíos y `print`/`console.log` en producción.
     - `04_ui_tokens`: colores literales (`#HEX`, `rgb()`, `Color(0x...)`, `bg-[#...]`) fuera de tema y paridad 1:1 de claves entre `ui.tokens_source` y `ui.tokens_json`.
     - `05_dependencies`: paquetes vetados en `harness.config.yaml` (ej. telemetría no consentida).
   - **Cuándo falla (`exit 1`):** Falla algún test/linter, se rompe una frontera de imports, hay colores hardcoded o deriva en `tokens.json`.

4. **`sync-sdd`** (`python .ai-harness/skills/sync-sdd/runner.py --check --strict`)
   - **Para qué sirve:** Es el sensor determinista **OpenSpec + Spec Anchor** que garantiza paridad 100% bidireccional entre `modules/*.md` y el código.
   - **Qué revisa:**
     - **Deriva por hash (`memory/sync-state.json`):** compara el SHA-256 de cada `modules/*.md` y de todos sus `target_path`/`target_paths` contra la línea base (`--baseline`).
     - **Mapa de implementación:** comprueba que cada `Ruta en disco` es un archivo real (no carpeta), que su símbolo aparece en el archivo (`--strict`) y que el archivo de `Pruebas unitarias` existe en disco.
     - **Anclas `@sdd` bidireccionales:** detecta anclas huérfanas (`SDD-ORPHAN-ANCHOR`), reglas `BR-*` (`CRITICAL`/`WARNING`/`INFO`) o contratos `CT-*` sin ancla (`SDD-UNANCHORED-SPEC`) y *anchor stuffing* (`SDD-ANCHOR-STUFFING`).
     - **Cobertura `Código → Spec`:** detecta archivos en `src/`, `lib/` o `scripts/` fuera de todo `MOD-*` (`uncovered_source_files`).
     - **Propuestas en `changes/`:** detecta tareas `[ ]` abiertas.
   - **Cuándo falla (`exit 1`):** Hay deriva de hash (`DIVERGED`), rutas o tests rotos, anclas huérfanas o faltantes (`--strict`), archivos sin módulo (`--strict`) o tareas pendientes.

5. **`harness-status`** (`python .ai-harness/skills/harness-status/runner.py`)
   - **Para qué sirve:** Dashboard unificado de salud del repositorio en un solo comando (ideal para humanos y pipelines).
   - **Cómo funciona:** Ejecuta en cadena `harness-validator --strict`, `preflight` y `sync-sdd --check` (vía `--json`), agrega métricas de cobertura `@sdd`, deriva y carpetas sin módulo, e imprime los **próximos pasos recomendados**.
   - **Cuándo falla (`exit 1`):** Si cualquiera de las 3 puertas falla.

6. **`propose-change`** (`python .ai-harness/skills/propose-change/runner.py <slug> --module <MOD-id> --title "..."`)
   - **Para qué sirve:** Materializa la **Regla #1 (SDD-First absoluto)**: ningún cambio se programa sin registro previo.
   - **Cómo funciona:** Crea `.ai-harness/sdd/changes/<YYYY-MM-DD>-<slug>/` con `proposal.md` (delta `+`/`~`/`-` e impacto en `@sdd`) y `tasks.md` a partir de las plantillas canónicas. Soporta `--tier fast_path | standard | core`.
   - **Cuándo falla (`exit 1`):** Si ya existe una propuesta con ese identificador o faltan parámetros obligatorios.

7. **`consolidate-change`** (`python .ai-harness/skills/consolidate-change/runner.py [change_id]`)
   - **Para qué sirve:** Cierra la fase de propuesta trasladando el cambio aprobado al historial inmutable.
   - **Cómo funciona:** Actualiza `status: CONSOLIDATED` y `consolidated_at` en `proposal.md`, actualiza `last_updated` en el módulo maestro correspondiente de `modules/` y mueve la carpeta de `changes/` a `archive/`.
   - **Cuándo falla (`exit 1`):** Si no existe la propuesta o hay múltiples activas sin especificar `change_id`.

8. **`app-builder`** (`python .ai-harness/skills/app-builder/runner.py`)
   - **Para qué sirve:** Orquestador de construcción end-to-end por fases (**Fase 0 SDD-First → Fase 1 Contratos/Tokens → Fase 2 Núcleo + TDD → Fase 3 UI/Adaptadores → Fase 4 Cierre**).
   - **Cómo funciona:** Lee `harness.config.yaml`, verifica módulos vivos y propuestas activas, y ejecuta los gates correspondientes a la fase (`--phase 1..4` o `all`) aplicando el protocolo *Early Stop* (cero invención ante ambigüedad).
   - **Cuándo falla (`exit 1`):** Si falla cualquiera de las puertas de la fase verificada (`harness-validator`, `preflight`, `sync-sdd --check --strict`).

9. **`launch-app`** (`python .ai-harness/skills/launch-app/runner.py`)
   - **Para qué sirve:** Arranca la aplicación en local de forma uniforme sin recordar comandos específicos de cada stack.
   - **Cómo funciona:** Lee `project.stack` y `project.launch_command` de `harness.config.yaml` (Flutter con selección de dispositivo/emulador, Python, Node/Web o Go) o acepta `--command`.
   - **Cuándo falla (`exit 1`):** Si falta el runtime/manifiesto del proyecto o el comando de arranque devuelve error.

10. **`git-publish`** (`python .ai-harness/skills/git-publish/runner.py push -m "<mensaje>"`)
    - **Para qué sirve:** Publica cambios en Git de forma gobernada **solo bajo orden explícita del usuario**.
    - **Cómo funciona:** Antes de hacer `git add`/`commit`/`push`, ejecuta 4 comprobaciones automáticas: bloqueo **SDD-First** (`[SDD-FIRST-VIOLATION]` si hay código modificado sin registro en `.ai-harness/sdd/`), `harness-validator`, `preflight` y `sync-sdd --check`. Tras el `push`, muestra el enlace directo para crear el MR/PR en GitLab o GitHub.
    - **Cuándo falla (`exit 1`):** Si hay cambios sin registro SDD, falla cualquier gate de validación, falta el mensaje de commit o falla el `push` remoto.

## Referencias

- `09-workflows.md` — cómo se exponen como comandos.
- `11-cierre-y-auditoria.md` — Definition of Done.
