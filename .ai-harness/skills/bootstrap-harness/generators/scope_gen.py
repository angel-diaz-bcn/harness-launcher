"""
Template-Driven Scope Generator: Genera archivos de scope (.ai-harness/scopes/block_*.md)
sin inventar árboles de carpetas ni APIs públicas inexistentes: refleja el código real si existe
o declara límites limpios y neutros basados en las capas configuradas.
"""

from __future__ import annotations

from pathlib import Path
from models import BootstrapManifest, ScopeDefinition, StackType


class ScopeGenerator:
    """Genera archivos de scope fieles a las rutas reales y arquitectura del proyecto."""

    def __init__(self, manifest: BootstrapManifest, harness_dir: Path | None = None) -> None:
        self.manifest = manifest
        self.harness_dir = Path(harness_dir).resolve() if harness_dir else Path(__file__).resolve().parents[3]
        self.workspace_root = self.harness_dir.parent
        self.scopes_dir = self.harness_dir / "scopes"

    def _inspect_real_structure(self, clean_path: str) -> str | None:
        target = self.workspace_root / clean_path
        if not target.is_dir():
            return None
        entries = sorted(
            [p for p in target.iterdir() if not p.name.startswith(".") and p.name != "__pycache__"],
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
        if not entries:
            return None
        lines = [f"{clean_path}/"]
        for idx, entry in enumerate(entries[:15]):
            connector = "└──" if idx == len(entries[:15]) - 1 else "├──"
            suffix = "/" if entry.is_dir() else ""
            lines.append(f"{connector} {entry.name}{suffix}")
        return "\n".join(lines)

    def _detect_public_entrypoint(self, clean_path: str, is_flutter: bool, is_python: bool, is_node: bool) -> str:
        target = self.workspace_root / clean_path
        if target.is_dir():
            for candidate in ("index.ts", "index.tsx", "index.js", "__init__.py", "mod.rs"):
                if (target / candidate).exists():
                    return f"`{clean_path}/{candidate}`"
        if is_python:
            return f"`{clean_path}/` (exportaciones declaradas en `MOD-*.md`)"
        if is_node:
            return f"`{clean_path}/` (símbolos exportados declarados en `MOD-*.md`)"
        if is_flutter:
            return f"`{clean_path}/` (librerías/símbolos exportados en `MOD-*.md`)"
        return f"`{clean_path}/` (interfaces exportadas en `MOD-*.md`)"

    def generate_scope(self, scope: ScopeDefinition) -> str:
        m = self.manifest
        raw_path = scope.path_roots[0] if scope.path_roots else f"src/{scope.name}"
        clean_path = raw_path.rstrip("/")
        is_flutter = m.stack.stack_type in (StackType.FLUTTER, StackType.DART)
        is_python = m.stack.stack_type == StackType.PYTHON
        is_node = m.stack.stack_type == StackType.NODE
        folder_prefix = "lib" if is_flutter else "src"

        real_tree = self._inspect_real_structure(clean_path)
        if real_tree:
            structure = real_tree
        elif m.architecture.layers:
            layer_lines = "\n".join(
                [f"├── {l}/" + (" " * max(1, 14 - len(l))) + f"# Capa de {l}" for l in m.architecture.layers[:-1]]
            )
            last_l = m.architecture.layers[-1]
            layer_lines += f"\n└── {last_l}/" + (" " * max(1, 14 - len(last_l))) + f"# Capa de {last_l}"
            structure = f"{clean_path}/\n{layer_lines}"
        else:
            structure = f"{clean_path}/  # Estructura definida por el Mapa de Implementación de MOD-{scope.name}"

        owned_responsibility = (
            f"Lógica, contratos y pruebas de {scope.title} dentro de `{clean_path}/` "
            f"siguiendo {m.architecture.style}."
        )

        public_api = self._detect_public_entrypoint(clean_path, is_flutter, is_python, is_node)
        forbidden_list = (
            ", ".join([f"`{p}`" for p in scope.forbidden_paths])
            if scope.forbidden_paths
            else "`Rutas internas privadas de otros bloques`"
        )

        if scope.name == "core":
            not_owned_items = """- Reglas de negocio privadas de las features funcionales.
- Componentes visuales específicos de una sola vista.
- Modificación directa de archivos del arnés o de pipelines de CI."""
        else:
            not_owned_items = f"""- Infraestructura transversal compartida (vive en `{folder_prefix}/core/` o equivalente configurado).
- Entidades, contratos o estado privado pertenecientes a otros módulos.
- Modificación directa de archivos del arnés o de pipelines de CI."""

        return f"""# Scope — {scope.title} (`block_{scope.name}`)

> Solo define límites y fronteras de responsabilidad. Contratos, esquemas e implementación se especifican en `.ai-harness/sdd/modules/`.

---

## 1. Identidad

| Campo | Valor |
|---|---|
| Bloque | {scope.title} |
| Dominio | {scope.description} |
| Ruta autorizada | `{clean_path}/` |
| Rutas prohibidas | {forbidden_list} |
| Estado | Límites estrictos y cerrados |

---

## 2. Propósito y Valor del Bloque

Es la autoridad responsable de **{scope.description}** dentro de {m.identity.name}.
Garantiza el aislamiento funcional del módulo, encapsulando sus estructuras internas y exponiendo únicamente los contratos declarados en OpenSpec.

---

## 3. Posee (Responsabilidades exclusivas)

- Modelos de datos, reglas de negocio e invariantes específicos de {scope.title}.
- {owned_responsibility}

---

## 4. No posee (Límites y exclusiones estrictas)

{not_owned_items}

---

## 5. Estructura de rutas

```text
{structure}
```

---

## 6. API Pública y Matriz de Dependencias

- **API Pública autorizada:** {public_api}.
- **Dependencias entrantes:** Solo módulos que consuman los contratos públicos `CT-*` documentados en `modules/`.
- **Prohibido:** Importar archivos internos privados de otro bloque.
"""
