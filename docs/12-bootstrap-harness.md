# 12 — bootstrap-harness: Inicializador del arnés

## Qué es

`bootstrap-harness` es la skill que transforma la plantilla neutra ("carcasa")
en un arnés completamente adaptado a un proyecto nuevo. Funciona mediante un
asistente conversacional guiado por la doctrina de `docs/` o mediante la ingesta
semántica de documentación previa depositada en `.ai-harness/input/`.

## Por qué existe

Adaptar manualmente un arnés a un proyecto nuevo exige editar más de 20 archivos:
`harness.config.yaml`, los 12 documentos de contexto, los scopes de escritura,
los ignorados de Git/IA, las decisiones iniciales y la primera spec. Hacerlo a mano:

1. **Provoca omisiones:** quedan textos residuales como `<PROYECTO>` o reglas
   inconsistentes entre archivos.
2. **Exige conocimiento previo:** una persona sin experiencia en la gobernanza
   del arnés no sabe qué valores espera cada validador.
3. **Desaprovecha documentación existente:** si el equipo ya dispone de un PRD
   o especificación técnica, redactar el arnés desde cero es duplicar esfuerzo.
4. **Desconecta las skills del stack real:** si el proyecto es Python o Node,
   skills como `launch-app` o `git-publish` deben adaptarse al lenguaje y a la
   plataforma (GitLab vs GitHub).

`bootstrap-harness` automatiza todo el proceso garantizando que, al concluir, el
repositorio queda 100% configurado, vinculado a su repositorio remoto y con todas
las puertas de validación en verde.

## Archivos implicados

```
.ai-harness/input/                 # Carpeta para depositar PRDs, briefs o especificaciones
.ai-harness/skills/bootstrap-harness/
├── skill.yaml                     # Manifiesto canónico de la skill
├── runner.py                      # Punto de entrada CLI con validación final
├── models.py                      # Modelos tipados con Pydantic v2
├── input_scanner.py               # Motor de escaneo e ingesta de documentos
├── prompter.py                    # Entrevistador interactivo con referencias a docs/
├── generator.py                   # Compilador y generador atómico 360°
└── SKILL.md                       # Especificación técnica de la skill

.agents/skills/bootstrap-harness/SKILL.md  # Documentación operativa para agentes y usuarios
.clinerules/workflows/bootstrap-harness.md # Workflow invocable (/bootstrap-harness.md)
```

## Mecánica interna

### 1. Ingesta de contexto previo (Document-Aware)

Antes de iniciar las preguntas, el motor `InputScanner` revisa `.ai-harness/input/` y también inspecciona el codebase real (`src/`, `lib/`, `pubspec.yaml`, `package.json`, `pyproject.toml`, `go.mod`).
Si encuentra archivos `.md`, `.txt`, `.json`, `.yaml` o código fuente existente, extrae:

- Nombre comercial y descripción del producto.
- Stack tecnológico real (`Flutter`, `Python`, `Node/TS`, `Go`, `Rust`).
- Módulos reales existentes en `src/`/`lib/` o declarados en la documentación (evitando inventar rutas).
- Requisitos de privacidad y persistencia.

Al finalizar el bootstrap, `HarnessGenerator` deja un sello histórico en `.ai-harness/input/README.md` indicando que `input/` no es verdad viva y que la autoridad vigente reside en `.ai-harness/sdd/modules/*.md`.

#### ¿Por qué se crea `.ai-harness/input/manifest.yaml`?

En el modo asistido por IA, el agente lee los documentos libres del usuario (PRDs, briefs, notas) y **no** edita los más de 20 archivos del arnés uno a uno a mano. En su lugar, compila primero un contrato intermedio en `.ai-harness/input/manifest.yaml` y ejecuta `runner.py --manifest .ai-harness/input/manifest.yaml`. Esto garantiza tres cosas:

1. **Validación estricta de esquema (`BootstrapManifest` en `models.py`):** Pydantic verifica antes de escribir en disco que no falta ningún dato obligatorio (`identity`, `stack`, `scopes`, `failure_modes`, `adr_0001`).
2. **Generación atómica y coherente:** `HarnessGenerator` propaga los mismos nombres, slugs, rutas y reglas simultáneamente a `harness.config.yaml`, `context/`, `scopes/`, `design-system/`, `sdd/`, `.agents/`, `.clinerules/` y `AGENTS.md`, evitando inconsistencias.
3. **Reproducibilidad y auditoría inicial:** `manifest.yaml` queda en `.ai-harness/input/` como registro de cómo se parametrizó el arranque. **Importante:** tras el bootstrap, tanto los PRDs iniciales como `manifest.yaml` son únicamente **semilla histórica** (advertido en `input/README.md`); cualquier evolución posterior se hace en `.ai-harness/sdd/changes/` y `modules/`.

### 2. Entrevista accesible guiada por docs/

El módulo `Prompter` guía al usuario mediante un formato universal diseñado tanto
para desarrolladores como para perfiles no técnicos:

```mermaid
flowchart TD
    IN[Documentación en .ai-harness/input/] --> SCAN[Escaneo semántico]
    SCAN --> F1[1. Identidad del Producto docs/01]
    F1 --> F2[2. Stack & Plataformas docs/08]
    F2 --> F3[3. Módulos & Scopes docs/04]
    F3 --> F4[4. UI, Tokens & Privacidad docs/06]
    F4 --> F5[5. Modos de Fallo & ADR docs/07]
    F5 --> F6[6. Repositorio Git: GitLab vs GitHub]
    F6 --> GEN[Generación atómica 360°]
    GEN --> VAL[Puerta de enlace: harness-validator]
```

Cada pregunta incluye:
- **Explicación llana:** *"¿Por qué importa?"* sin jerga innecesaria.
- **Fundamento canónico:** cita explícitamente el documento de `docs/` que rige la norma.
- **Opciones numeradas:** con la opción técnica más recomendada señalada.
- **🤖 Decidir por mí:** la IA deduce la mejor decisión técnica basándose en la
  documentación previa o en el estándar de la industria.
- **✏️ Campo abierto:** permite especificar respuestas personalizadas.

### 3. Detección Git (GitLab vs GitHub) y autenticación segura

Por cumplimiento estricto de `security_privacy.md`, **nunca se solicitan ni
almacenan contraseñas en el repositorio**.

1. **Detección automática del proveedor:** analiza la URL y distingue entre
   GitLab (`gitlab.com`), GitHub (`github.com`) o Bitbucket.
2. **Autenticación SSH o HTTPS:**
   - Si es **SSH** (`git@...`): ejecuta una verificación en vivo (`ssh -T`)
     para confirmar la autorización del usuario.
   - Si es **HTTPS** (`https://...`): delega la gestión en el Git Credential Manager
     del sistema operativo mediante *Personal Access Tokens* (PAT).
3. **Pipeline CI/CD automático:** genera `.gitlab-ci.yml` o `.github/workflows/harness-ci.yml`
   para correr `harness-validator` y `preflight` en cada push o Merge/Pull Request.

### 4. Adaptación polimórfica de skills

`bootstrap-harness` no duplica ni reescribe los runners Python por proyecto; los adapta mediante **`harness.config.yaml`** + **`SkillsGenerator`**:

- **`preflight`:** lee `project.stack`, `project.test_command`, `architecture.*` (`features`, `forbidden_by_feature`, `forbidden_packages`, `persistence_feature`), `ui.*` (`tokens_json`, `tokens_source`, `token_feature`) e `invariants.profile` (`none` vs `streaming`).
- **`harness-validator`:** lee `context.required`, `scopes.*`, `memory.*`, `sdd.*` y `legacy_terms`.
- **`sync-sdd`:** lee `sdd.implementation_map_heading` y `sdd.require_all_anchors`.
- **`launch-app`:** ejecuta el comando real del stack configurado en `harness.config.yaml` (`uvicorn` en Python, `npm run dev` en Node, `go run` en Go, `flutter run` con selector de dispositivos en Flutter).
- **`git-publish`:** lee `sdd.strict_sdd_first` y tras publicar emite el enlace directo para crear el **Merge Request** en GitLab o el **Pull Request** en GitHub.
- **`app-builder`:** lee `project.name`, `project.stack`, `project.test_command` y `sdd.strict_sdd_first`.
- **Documentación y registro:** `SkillsGenerator` regenera `.agents/skills/*/SKILL.md`, `.clinerules/workflows/*.md` y `.ai-harness/skills/registry.yaml` personalizados para el producto destino.

### 5. Generación atómica 360°

`HarnessGenerator` escribe o reescribe en una única pasada coherente:

| Artefacto | Contenido generado |
|---|---|
| `harness.config.yaml` | Nombre, slug, stack, comandos de launch/test, proveedor Git, scopes y paquetes prohibidos. |
| `AGENTS.md` | Orquestador puro: mantiene la carga JIT estricta y tabla de tareas sin reglas de negocio. |
| `README.md` | Presentación del producto real, URL de repo, comandos de arranque y guía para agentes. |
| `.gitignore` / `.aiignore` | Exclusiones específicas del stack elegido (builds, cachés, virtualenvs) y secretos. |
| `.ai-harness/context/*.md` | Los 12 documentos normativos redactados según las decisiones de la entrevista. |
| `.ai-harness/scopes/block_*.md` | Un archivo de scope por módulo con `path_roots` y `forbidden_paths` explícitos. |
| `.ai-harness/memory/failure_modes.md` | 5 modos de fallo iniciales (`FM-01` a `FM-05`) adaptados al stack. |
| `.ai-harness/memory/decisions/` | `ADR-0001` documentando la elección del stack y arquitectura. |
| `.ai-harness/design-system/tokens.json` | Tokens de color, tipografía y espaciado (marcados `provisional: true` si no se especificaron en el brief/entrevista). |
| `.ai-harness/sdd/modules/*.md` | Módulos vivos consolidados (`core.md`, dominio, motores `MOD-*-engine` y UI funcional) con severidades en `BR-*` y mapa de implementación. |
| `.ai-harness/input/README.md` | Sello histórico post-bootstrap para que ningún agente confunda `input/` con la verdad viva. |
| `.gitlab-ci.yml` / GitHub Actions | Canalización remota de calidad en GitLab o GitHub. |

### 6. Modos de ejecución del runner

```bash
# 1. Modo interactivo estándar (recomendado para nuevos proyectos):
python .ai-harness/skills/bootstrap-harness/runner.py --interactive

# 2. Modo simulación (inspecciona qué generaría sin tocar el disco):
python .ai-harness/skills/bootstrap-harness/runner.py --interactive --dry-run

# 3. Modo desatendido mediante manifiesto YAML:
python .ai-harness/skills/bootstrap-harness/runner.py --manifest mi-producto.yaml
```

### 7. Siguiente paso tras el *bootstrap*: construcción end-to-end con `app-builder`

Una vez generado y verificado el arnés, el desarrollo completo del producto se orquesta con la skill **`app-builder`**:

1. **Fase 0 (SDD-First):** asegurar que todos los módulos (incluidos `MOD-*-engine`) y cambios están registrados en `.ai-harness/sdd/changes/` y consolidados en `modules/`.
2. **Fase 1 (contratos y tokens):** verificar contratos `CT-*`, tokens no `PROVISIONAL` y `preflight`.
3. **Fase 2 (núcleo y TDD):** implementar lógica pura con anclas `@sdd` y superar el 100% de tests (**Gate 1**).
4. **Fase 3 (UI / adaptadores):** implementar vistas/componentes con tokens y Especificación funcional de UI.
5. **Fase 4 (cierre):** ejecutar `python .ai-harness/skills/app-builder/runner.py` (o `harness-status`) y fijar `sync-sdd --baseline`.

## Qué valida el arnés

`harness-validator` (`check_skills`) comprueba sobre esta skill:

1. Existencia obligatoria de `skill.yaml` y `runner.py`.
2. Presencia de la documentación canónica en `.agents/skills/bootstrap-harness/SKILL.md`.
3. Registro activo en `.ai-harness/skills/registry.yaml`.
4. Sintaxis válida del runner y correspondencia del comando de ejecución.

## Referencias

- `08-skills-y-validadores.md` — arquitectura de las skills del arnés.
- `09-workflows.md` — workflow `/bootstrap-harness.md`.
- `MANIFEST.md` — lista canónica de elementos del arnés.
