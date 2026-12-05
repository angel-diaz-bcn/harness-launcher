"""Utilidades compartidas para los checks de preflight (multi-stack)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

StackType = Literal["flutter", "dart", "node", "python", "go", "unknown"]


def find_project_root(start: Path) -> Path | None:
    """Busca la raíz del proyecto localizando archivos de manifiesto o harness.config.yaml."""
    current = start.resolve()
    manifest_names = {
        "pubspec.yaml",
        "package.json",
        "pyproject.toml",
        "setup.py",
        "requirements.txt",
        "go.mod",
        "Cargo.toml",
        "harness.config.yaml",
    }
    for candidate in [current, *current.parents]:
        for name in manifest_names:
            if (candidate / name).exists():
                return candidate
    return None


_IGNORED_DIRS = {
    ".dart_tool", "build", ".git", "node_modules", "dist",
    ".next", ".expo", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".ai-harness", ".agents", ".clinerules", ".gemini", "tests", "test",
}


def configured_source_roots(root: Path) -> list[Path]:
    """Devuelve las raíces de código configuradas en scopes.path_roots y raíces estándar."""
    candidates: list[Path] = []
    try:
        from harness_config import load_config
        cfg = load_config(root)
        for raw in cfg.get("scopes", {}).get("path_roots", []) or []:
            rel = str(raw).strip().strip("/")
            if not rel:
                continue
            p = (root / rel).resolve()
            if p.exists() and p.is_dir():
                candidates.append(p)
    except Exception:
        pass

    for alt in ("lib", "src", "app"):
        p = (root / alt).resolve()
        if p.exists() and p.is_dir():
            candidates.append(p)

    # Deduplicar preservando orden
    unique: list[Path] = []
    for c in candidates:
        if c not in unique:
            unique.append(c)
    return unique


def get_project_stacks(root: Path) -> list[StackType]:
    """Detecta todos los stacks presentes en la raíz o en las raíces configuradas."""
    search_dirs = [root, *configured_source_roots(root)]
    found: list[StackType] = []

    def _add(st: StackType) -> None:
        if st not in found:
            found.append(st)

    for d in search_dirs:
        if (d / "pubspec.yaml").exists():
            _add("flutter")
        if (d / "package.json").exists():
            _add("node")
        if (d / "pyproject.toml").exists() or (d / "setup.py").exists() or (d / "requirements.txt").exists():
            _add("python")
        if (d / "go.mod").exists():
            _add("go")

    return found or ["unknown"]


def get_project_stack(root: Path) -> StackType:
    """Devuelve el stack principal del proyecto."""
    return get_project_stacks(root)[0]


def project_name(root: Path) -> str:
    """Devuelve el nombre del proyecto desde su manifiesto según el stack."""
    # 1. Flutter / Dart
    pubspec = root / "pubspec.yaml"
    if pubspec.exists():
        for line in read_text(pubspec).splitlines():
            stripped = line.strip()
            if stripped.startswith("name:"):
                return stripped.split("name:", 1)[1].strip()

    # 2. Node
    pkg = root / "package.json"
    if pkg.exists():
        match = re.search(r'"name"\s*:\s*"([^"]+)"', read_text(pkg))
        if match:
            return match.group(1).split("/")[-1]

    # 3. Python pyproject.toml
    pyproj = root / "pyproject.toml"
    if pyproj.exists():
        match = re.search(r'name\s*=\s*"([^"]+)"', read_text(pyproj))
        if match:
            return match.group(1)

    # 4. harness.config.yaml
    harness_cfg = root / "harness.config.yaml"
    if harness_cfg.exists():
        try:
            from harness_config import load_config
            cfg = load_config(root)
            return cfg.get("project", {}).get("slug", "project")
        except Exception:
            pass

    return "project"


def pubspec_name(root: Path) -> str:
    """Compatibilidad hacia atrás para checks que llamen pubspec_name."""
    return project_name(root)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def source_files(root: Path, relative: str | None = None) -> list[Path]:
    """Devuelve archivos de código fuente según los stacks y raíces del proyecto.

    Excluye estrictamente herramientas del arnés (.ai-harness, .agents, .clinerules)
    para no confundir el tooling de gobernanza con el código fuente del producto.
    """
    if relative:
        base = root / relative
        bases = [base] if base.exists() else []
    else:
        bases = configured_source_roots(root)

    if not bases:
        return []

    stacks = get_project_stacks(root)
    ext_map: dict[str, set[str]] = {
        "flutter": {".dart"},
        "dart": {".dart"},
        "node": {".ts", ".tsx", ".js", ".jsx"},
        "python": {".py"},
        "go": {".go"},
    }
    extensions: set[str] = set()
    for st in stacks:
        extensions.update(ext_map.get(st, set()))
    if not extensions:
        extensions = {".dart", ".ts", ".tsx", ".js", ".jsx", ".py", ".go"}

    files: set[Path] = set()
    for base in bases:
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in extensions:
                continue
            if _IGNORED_DIRS.intersection(path.parts):
                continue
            files.add(path)
    return sorted(files)


def dart_files(root: Path, relative: str | None = None) -> list[Path]:
    """Compatibilidad: llama a source_files."""
    return source_files(root, relative)


def feature_of(path: Path, root: Path) -> str | None:
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        return None
    # Soporta lib/features/<f>/, src/features/<f>/, <subproj>/features/<f>/, features/<f>/, lib|src|app/<f>/
    match = re.search(r"(?:^|/)features/([a-z0-9_]+)/", relative)
    if match:
        return match.group(1)
    match_direct = re.match(r"(?:lib|src|app)/([a-z0-9_]+)/", relative)
    if match_direct and match_direct.group(1) not in ("core", "app", "theme", "common", "utils"):
        return match_direct.group(1)
    return None


def import_paths(content: str) -> list[tuple[int, str]]:
    """Extrae rutas de import para Dart, TypeScript/JavaScript y Python."""
    imports: list[tuple[int, str]] = []

    # 1. Dart y JS/TS: import ... from 'path' o import 'path' o require('path')
    js_dart_pattern = re.compile(
        r"""(?:import\s+(?:[\w*\s{},]+\s+from\s+)?['"]([^'"]+)['"]|require\s*\(\s*['"]([^'"]+)['"]\s*\))""",
        re.MULTILINE,
    )
    for match in js_dart_pattern.finditer(content):
        path = match.group(1) or match.group(2)
        if path:
            line = content[: match.start()].count("\n") + 1
            imports.append((line, path))

    # 2. Python: from path import ... o import path
    py_pattern = re.compile(
        r"""^\s*(?:from\s+([a-zA-Z0-9_\.]+)\s+import|import\s+([a-zA-Z0-9_\.]+))""",
        re.MULTILINE,
    )
    for match in py_pattern.finditer(content):
        mod = match.group(1) or match.group(2)
        if mod:
            line = content[: match.start()].count("\n") + 1
            imports.append((line, mod))

    return imports
