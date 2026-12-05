"""diff-review: empaqueta git diff + proposal.md activo para revisión adversaria bajo demanda."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

current_dir = Path(__file__).resolve().parent
harness_dir = current_dir.parent.parent
workspace_root = harness_dir.parent


def _latest_proposal(changes_dir: Path) -> Path | None:
    if not changes_dir.exists():
        return None
    dirs = sorted(
        (d for d in changes_dir.iterdir() if d.is_dir() and (d / "proposal.md").is_file()),
        reverse=True,
    )
    return (dirs[0] / "proposal.md") if dirs else None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Empaqueta git diff y proposal.md activo para revisión adversaria aislada"
    )
    parser.add_argument(
        "--staged",
        action="store_true",
        help="Usa 'git diff --cached' en lugar del diff completo contra HEAD",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=600,
        help="Máximo de líneas de diff incluidas en el paquete (default: 600)",
    )
    args = parser.parse_args()

    cmd = ["git", "diff"] + (["--cached"] if args.staged else ["HEAD"])
    cmd.extend(["--", ".", ":!*.lock", ":!package-lock.json", ":!pnpm-lock.yaml"])
    res = subprocess.run(cmd, cwd=workspace_root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    diff_text = res.stdout or ""
    if not diff_text.strip():
        print("[diff-review] No hay cambios en git diff para revisar.")
        return

    diff_lines = diff_text.splitlines()
    truncated = len(diff_lines) > args.max_lines
    clipped_diff = "\n".join(diff_lines[: args.max_lines])

    proposal_path = _latest_proposal(harness_dir / "sdd" / "changes")
    proposal_text = (
        proposal_path.read_text(encoding="utf-8", errors="ignore")
        if proposal_path
        else "(Sin propuesta activa en .ai-harness/sdd/changes/)"
    )

    out_path = harness_dir / "memory" / "ephemeral_feedback" / "diff_review_input.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    trunc_note = f"\n> *(Diff truncado a {args.max_lines} de {len(diff_lines)} líneas)*\n" if truncated else ""

    package = f"""# Paquete de revisión adversaria (`diff-review`)

## 1. Propuesta OpenSpec activa
{proposal_text.strip()}

## 2. Diff de cambios
{trunc_note}
```diff
{clipped_diff}
```
"""
    out_path.write_text(package, encoding="utf-8")
    print(f"[diff-review] Paquete generado en {out_path.relative_to(workspace_root)} ({min(len(diff_lines), args.max_lines)} líneas).")


if __name__ == "__main__":
    main()
