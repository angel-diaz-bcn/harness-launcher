"""consolidate-change: consolida una propuesta OpenSpec aprobada, actualiza el módulo y archiva en archive/."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

current_dir = Path(__file__).resolve().parent
harness_dir = current_dir.parent.parent
workspace_root = harness_dir.parent


def _extract_value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}:[ \t]*(.+)$", content, re.MULTILINE)
    if not match:
        return None
    raw = re.sub(r"\s+#.*$", "", match.group(1)).strip()
    return raw.strip("\"'")


def _find_module_file(modules_dir: Path, mod_id: str) -> Path | None:
    if not modules_dir.is_dir() or not mod_id:
        return None
    for mod_path in sorted(modules_dir.glob("*.md")):
        if mod_path.name in {"README.md", "INDEX.md"}:
            continue
        text = mod_path.read_text(encoding="utf-8", errors="ignore")
        if _extract_value(text, "module_id") == mod_id:
            return mod_path
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Consolida y archiva una propuesta OpenSpec")
    parser.add_argument("change_id", nargs="?", default="", help="Nombre de la carpeta en changes/ (ej. 2026-11-19-add-oauth)")
    args = parser.parse_args()

    sdd_dir = harness_dir / "sdd"
    changes_dir = sdd_dir / "changes"
    archive_dir = sdd_dir / "archive"
    modules_dir = sdd_dir / "modules"

    archive_dir.mkdir(parents=True, exist_ok=True)

    target_change = None
    if args.change_id:
        clean_id = Path(args.change_id).name
        candidate = changes_dir / clean_id
        if candidate.is_dir():
            target_change = candidate
    else:
        folders = [f for f in changes_dir.iterdir() if f.is_dir() and not f.name.startswith(".")]
        if len(folders) == 1:
            target_change = folders[0]
        elif len(folders) > 1:
            print("Hay múltiples propuestas activas. Especifica cuál consolidar:", file=sys.stderr)
            for f in folders:
                print(f"  - {f.name}", file=sys.stderr)
            sys.exit(1)

    if not target_change or not target_change.exists():
        print(f"No se encontró ninguna propuesta activa en '{changes_dir}'.", file=sys.stderr)
        sys.exit(1)

    today = datetime.now().strftime("%Y-%m-%d")
    proposal_path = target_change / "proposal.md"
    mod_file: Path | None = None
    mod_id = ""

    if proposal_path.exists():
        content = proposal_path.read_text(encoding="utf-8")
        mod_id = _extract_value(content, "module") or ""
        mod_file = _find_module_file(modules_dir, mod_id)

        updated = re.sub(r"^status:\s*.+$", "status: CONSOLIDATED", content, flags=re.MULTILINE)
        if "consolidated_at:" not in updated:
            updated = re.sub(
                r"^(status:\s*CONSOLIDATED)$",
                f'\\1\nconsolidated_at: "{today}"',
                updated,
                flags=re.MULTILINE,
            )
        proposal_path.write_text(updated, encoding="utf-8")

        if mod_file and mod_file.exists():
            mod_text = mod_file.read_text(encoding="utf-8")
            if re.search(r"^last_updated:\s*.+$", mod_text, re.MULTILINE):
                mod_text = re.sub(
                    r"^last_updated:\s*.+$",
                    f'last_updated: "{today}"',
                    mod_text,
                    flags=re.MULTILINE,
                )
                mod_file.write_text(mod_text, encoding="utf-8")
        elif mod_id:
            print(
                f"Aviso: No se encontró el módulo '{mod_id}' en .ai-harness/sdd/modules/. "
                "Asegúrate de crearlo antes de implementar.",
                file=sys.stderr,
            )

    dest_folder = archive_dir / target_change.name
    if dest_folder.exists():
        print(f"Aviso: La carpeta '{dest_folder.name}' ya existía en archive/. Se sobrescribe.", file=sys.stderr)
        shutil.rmtree(dest_folder)

    shutil.move(str(target_change), str(dest_folder))

    print("Propuesta consolidada y archivada con éxito:")
    print(f"  Origen:  .ai-harness/sdd/changes/{target_change.name}")
    print(f"  Destino: .ai-harness/sdd/archive/{target_change.name}")
    if mod_file:
        print(f"  Módulo:  .ai-harness/sdd/modules/{mod_file.name} (last_updated={today})")
    print("\nEl estado es ahora CONSOLIDATED. Implementa las tareas y anclas @sdd.")
    print("Al finalizar, verifica con `sync-sdd --check --strict` y refresca con `sync-sdd --baseline`.")


if __name__ == "__main__":
    main()
