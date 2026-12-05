"""propose-change: inicializa una propuesta de cambio OpenSpec en .ai-harness/sdd/changes/."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

current_dir = Path(__file__).resolve().parent
harness_dir = current_dir.parent.parent
workspace_root = harness_dir.parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Inicializa una propuesta de cambio OpenSpec")
    parser.add_argument("slug", help="Slug descriptivo del cambio (ej. add-oauth-login)")
    parser.add_argument("--title", default="", help="Título legible del cambio")
    parser.add_argument("--module", default="MOD-core", help="ID del módulo afectado (ej. MOD-auth)")
    parser.add_argument(
        "--tier",
        choices=["fast_path", "standard", "core"],
        default=None,
        help="Nivel de rigurosidad (default: fast_path con --bugfix, standard en otro caso)",
    )
    parser.add_argument(
        "--bugfix",
        action="store_true",
        help="Activa el Bugfix Gate: exige --repro con fallo demostrado antes de crear la propuesta",
    )
    parser.add_argument(
        "--repro",
        default="",
        help="Comando de reproducción del fallo que debe devolver exit != 0 (obligatorio con --bugfix)",
    )
    args = parser.parse_args()

    tier = args.tier or ("fast_path" if args.bugfix else "standard")
    repro_evidence = ""
    if args.bugfix:
        if not args.repro.strip():
            print(
                "Error: --bugfix requiere --repro \"<comando>\" para verificar la reproducción en rojo.",
                file=sys.stderr,
            )
            sys.exit(1)
        repro_res = subprocess.run(
            args.repro,
            shell=True,
            cwd=workspace_root,
            capture_output=True,
            text=True,
        )
        if repro_res.returncode == 0:
            print(
                f"[BUGFIX-NOT-REPRODUCED] El comando '{args.repro}' devolvió exit 0; "
                "reproduce el fallo en rojo antes de proponer el parche.",
                file=sys.stderr,
            )
            sys.exit(1)
        tail = ((repro_res.stderr or "") + "\n" + (repro_res.stdout or "")).strip().splitlines()[-10:]
        snippet = "\n".join(f"> {line}" for line in tail) if tail else "> (sin salida)"
        repro_evidence = (
            f"- [x] Reproducción en rojo verificada (`{args.repro}`, exit {repro_res.returncode})\n"
            f"{snippet}\n"
            "- [ ] Implementar corrección mínima manteniendo el test en verde\n\n"
        )

    sdd_dir = harness_dir / "sdd"
    templates_dir = sdd_dir / "templates"
    changes_dir = sdd_dir / "changes"

    clean_slug = re.sub(r"[^a-zA-Z0-9_-]", "-", args.slug.strip().lower()).strip("-")
    date_prefix = datetime.now().strftime("%Y-%m-%d")
    change_folder_name = f"{date_prefix}-{clean_slug}"
    target_change_dir = changes_dir / change_folder_name

    if target_change_dir.exists():
        print(f"Error: Ya existe la propuesta '{change_folder_name}' en changes/", file=sys.stderr)
        sys.exit(1)

    target_change_dir.mkdir(parents=True, exist_ok=True)

    # Leer templates
    proposal_template = (templates_dir / "proposal.template.md").read_text(encoding="utf-8")
    tasks_template = (templates_dir / "tasks.template.md").read_text(encoding="utf-8")

    title = args.title or clean_slug.replace("-", " ").capitalize()
    today_str = datetime.now().strftime("%Y-%m-%d")

    # Personalizar propuesta
    proposal_content = (
        proposal_template.replace("[Título Breve del Cambio]", title)
        .replace("[YYYY-MM-DD]-[slug-del-cambio]", change_folder_name)
        .replace("[YYYY-MM]-[slug-del-cambio]", change_folder_name)
        .replace("[Título del cambio]", title)
        .replace("MOD-[slug]", args.module)
        .replace("YYYY-MM-DD", today_str)
        .replace("tier: standard", f"tier: {tier}")
    )

    # Personalizar tasks
    tasks_content = tasks_template.replace("[Título del Cambio]", title).replace(
        "[slug-del-cambio]", change_folder_name
    )
    if repro_evidence:
        tasks_content = repro_evidence + tasks_content

    (target_change_dir / "proposal.md").write_text(proposal_content, encoding="utf-8")
    (target_change_dir / "tasks.md").write_text(tasks_content, encoding="utf-8")

    print(f"Propuesta OpenSpec creada con éxito en:")
    print(f"  {target_change_dir.relative_to(workspace_root)}/")
    print(f"  - proposal.md (Delta de especificación)")
    print(f"  - tasks.md    (Checklist de implementación)")
    print(f"\nSiguiente paso: Completa el delta en proposal.md y revísalo con el desarrollador.")


if __name__ == "__main__":
    main()

