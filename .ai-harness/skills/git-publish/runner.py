"""
Git Publish Skill Runner.
"""

import argparse
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

harness_dir = Path(__file__).resolve().parents[2]
skills_git_publish_dir = Path(__file__).resolve().parent
if str(skills_git_publish_dir) not in sys.path:
    sys.path.insert(0, str(skills_git_publish_dir))

skills_dir = Path(__file__).resolve().parent.parent
if str(skills_dir) not in sys.path:
    sys.path.insert(0, str(skills_dir))

from harness_config import load_config, require_dependencies

require_dependencies()

from models import GitAction, GitPublishConfig, GitPublishResult


def _run_cmd(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    import os

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=check,
        env=env,
    )


def _print_mr_pr_link(remote: str, branch: str, root: Path) -> None:
    res = _run_cmd(["git", "remote", "get-url", remote], cwd=root, check=False)
    if res.returncode != 0:
        return
    url = res.stdout.strip()
    clean = url[:-4] if url.endswith(".git") else url

    if "gitlab.com" in clean:
        parts = clean.split("gitlab.com", 1)[1].lstrip("/:")
        print(f"\n\033[1;36m[GitLab] Crear o revisar Merge Request:\033[0m")
        print(f"👉 \033[4mhttps://gitlab.com/{parts}/-/merge_requests/new?merge_request%5Bsource_branch%5D={branch}\033[0m\n")
    elif "github.com" in clean:
        parts = clean.split("github.com", 1)[1].lstrip("/:")
        print(f"\n\033[1;36m[GitHub] Crear o revisar Pull Request:\033[0m")
        print(f"👉 \033[4mhttps://github.com/{parts}/pull/new/{branch}\033[0m\n")


def _get_current_branch(root: Path) -> str:
    res = _run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, check=False)
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return "main"


def _check_sdd_first_traceability(root: Path) -> bool:
    """Verifica que todo cambio en código de producto tenga registro previo en .ai-harness/sdd/."""
    try:
        cfg = load_config(root)
        strict_sdd = bool(cfg.get("sdd", {}).get("strict_sdd_first", True))
    except Exception:
        strict_sdd = True

    if not strict_sdd:
        return True

    res = _run_cmd(["git", "status", "--porcelain"], cwd=root, check=False)
    if res.returncode != 0:
        return True

    product_prefixes = ("src/", "lib/", "app/", "tests/", "test/")
    has_product_changes = False
    has_sdd_record = False

    for line in res.stdout.splitlines():
        if len(line) < 4:
            continue
        path_part = line[3:].strip().strip('"')
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip().strip('"')
        norm = path_part.replace("\\", "/")
        if norm.startswith(".ai-harness/sdd/"):
            has_sdd_record = True
        elif norm.startswith(product_prefixes):
            has_product_changes = True

    if has_product_changes and not has_sdd_record:
        print(
            "\033[91m[SDD-FIRST-VIOLATION] Hay cambios en código de producto sin registro en .ai-harness/sdd/ "
            "(changes/, modules/ o archive/).\033[0m\n"
            "Regla #1: Prohibido hacer nada sin registro SDD-First. Ejecuta primero `propose-change` y `consolidate-change`.",
            file=sys.stderr,
        )
        return False
    return True


def _run_preflight_checks(root: Path) -> bool:
    print("\033[1m[Git Publish] Running Harness & Preflight Validation Gates...\033[0m")

    if not _check_sdd_first_traceability(root):
        return False

    # 1. Run Harness Validator
    val_script = harness_dir / "skills" / "harness-validator" / "runner.py"
    if val_script.exists():
        res_val = _run_cmd([sys.executable, str(val_script)], cwd=root, check=False)
        if res_val.returncode != 0:
            print("\033[91m[ERROR] Harness Integrity Validation Failed!\033[0m\n" + res_val.stdout)
            return False

    # 2. Run Preflight
    pf_script = harness_dir / "skills" / "preflight" / "runner.py"
    if pf_script.exists():
        res_pf = _run_cmd([sys.executable, str(pf_script)], cwd=root, check=False)
        if res_pf.returncode != 0:
            print(
                "\033[91m[ERROR] Preflight Quality & Architecture Checks Failed!\033[0m\n"
                + res_pf.stdout
            )
            return False

    # 3. Run Sync-SDD (--check)
    sync_script = harness_dir / "skills" / "sync-sdd" / "runner.py"
    if sync_script.exists():
        res_sync = _run_cmd([sys.executable, str(sync_script), "--check"], cwd=root, check=False)
        if res_sync.returncode != 0:
            print(
                "\033[91m[ERROR] Sync-SDD Spec Anchor Check Failed!\033[0m\n"
                + res_sync.stdout
            )
            return False

    print("\033[92m[SUCCESS] All Harness pre-commit gates passed clean!\033[0m")
    return True


def _find_oversized_pending_files(
    root: Path, max_file_mb: float, paths: list[str] | None = None, tracked_only: bool = False
) -> list[tuple[str, float]]:
    """Detecta archivos pendientes de commit que superan max_file_mb antes de hacer stage."""
    cmd = ["git", "status", "--porcelain", "-uall"]
    if paths:
        cmd.extend(["--", *paths])
    res = _run_cmd(cmd, cwd=root, check=False)
    if res.returncode != 0 or not res.stdout.strip():
        return []

    limit_bytes = max_file_mb * 1024 * 1024
    oversized: list[tuple[str, float]] = []
    for line in res.stdout.splitlines():
        if len(line) < 4:
            continue
        status = line[:2]
        if tracked_only and status == "??":
            continue
        if "D" in status:
            continue
        rel_path = line[3:].strip().strip('"')
        if " -> " in rel_path:
            rel_path = rel_path.split(" -> ", 1)[1].strip().strip('"')
        candidate = root / rel_path
        try:
            if candidate.is_file():
                size = candidate.stat().st_size
                if size > limit_bytes:
                    oversized.append((rel_path, size / (1024 * 1024)))
        except OSError:
            continue
    return oversized


def execute_git_publish(config: GitPublishConfig, root: Path) -> GitPublishResult:
    target_branch = config.branch or _get_current_branch(root)
    preflight_passed = True

    if config.action in (GitAction.PUSH, GitAction.SYNC) and not config.skip_verify:
        preflight_passed = _run_preflight_checks(root)
        if not preflight_passed:
            return GitPublishResult(
                success=False,
                action=config.action,
                branch=target_branch,
                message="Aborted: Preflight checks failed. Fix violations before pushing.",
                preflight_passed=False,
                stdout="",
                stderr="Preflight gate check non-zero exit code.",
            )

    try:
        if config.action == GitAction.STATUS:
            res = _run_cmd(["git", "status"], cwd=root, check=False)
            return GitPublishResult(
                success=res.returncode == 0,
                action=config.action,
                branch=target_branch,
                message="Git status executed",
                preflight_passed=preflight_passed,
                stdout=res.stdout,
                stderr=res.stderr,
            )

        if config.action in (GitAction.PULL, GitAction.SYNC):
            print(
                f"\033[1m[Git Publish] Pulling latest changes from {config.remote}/{target_branch}...\033[0m"
            )
            pull_cmd = ["git", "pull"]
            if config.rebase:
                pull_cmd.append("--rebase")
            pull_cmd.extend([config.remote, target_branch])

            res_pull = _run_cmd(pull_cmd, cwd=root, check=False)
            if res_pull.returncode != 0:
                return GitPublishResult(
                    success=False,
                    action=config.action,
                    branch=target_branch,
                    message=f"Git pull failed: {res_pull.stderr}",
                    preflight_passed=preflight_passed,
                    stdout=res_pull.stdout,
                    stderr=res_pull.stderr,
                )
            print(res_pull.stdout)

        if config.action in (GitAction.PUSH, GitAction.SYNC):
            if not config.message:
                return GitPublishResult(
                    success=False,
                    action=config.action,
                    branch=target_branch,
                    message="Error: Commit message required for push/sync.",
                    preflight_passed=preflight_passed,
                    stdout="",
                    stderr="Missing --message parameter.",
                )

            # Guard: evitar incluir archivos gigantes por accidente en git add .
            if not config.allow_large and config.max_file_mb > 0:
                oversized = _find_oversized_pending_files(
                    root,
                    config.max_file_mb,
                    paths=config.paths or None,
                    tracked_only=config.tracked_only,
                )
                if oversized:
                    details = ", ".join(f"{p} ({sz:.1f} MB)" for p, sz in oversized[:5])
                    return GitPublishResult(
                        success=False,
                        action=config.action,
                        branch=target_branch,
                        message=(
                            f"Abortado antes de hacer stage: archivos > {config.max_file_mb:g} MB detectados: "
                            f"{details}. Añádelos a .gitignore o usa --tracked-only / --paths / --allow-large."
                        ),
                        preflight_passed=preflight_passed,
                        stdout="",
                        stderr="Oversized pending files detected.",
                    )

            # Stage changes
            if config.paths:
                print(f"\033[1m[Git Publish] Staging selected paths ({len(config.paths)})...\033[0m")
                _run_cmd(["git", "add", "--", *config.paths], cwd=root, check=True)
            elif config.tracked_only:
                print("\033[1m[Git Publish] Staging tracked changes (git add -u)...\033[0m")
                _run_cmd(["git", "add", "-u"], cwd=root, check=True)
            else:
                print("\033[1m[Git Publish] Staging changes (git add .)...\033[0m")
                _run_cmd(["git", "add", "."], cwd=root, check=True)

            # Check if there are staged changes to commit
            status_res = _run_cmd(["git", "status", "--porcelain"], cwd=root, check=True)
            if status_res.stdout.strip():
                print(
                    f"\033[1m[Git Publish] Committing changes with message: '{config.message}'...\033[0m"
                )
                commit_res = _run_cmd(
                    ["git", "commit", "-m", config.message], cwd=root, check=False
                )
                if commit_res.returncode != 0 and "nothing to commit" not in commit_res.stdout:
                    return GitPublishResult(
                        success=False,
                        action=config.action,
                        branch=target_branch,
                        message=f"Git commit failed: {commit_res.stderr}",
                        preflight_passed=preflight_passed,
                        stdout=commit_res.stdout,
                        stderr=commit_res.stderr,
                    )
            else:
                print(
                    "\033[33m[Git Publish] No uncommitted changes found. Proceeding to push...\033[0m"
                )

            # Push to remote
            print(f"\033[1m[Git Publish] Pushing to {config.remote}/{target_branch}...\033[0m")
            push_res = _run_cmd(
                ["git", "push", "-u", config.remote, target_branch],
                cwd=root,
                check=False,
            )
            if push_res.returncode != 0:
                return GitPublishResult(
                    success=False,
                    action=config.action,
                    branch=target_branch,
                    message=f"Git push failed: {push_res.stderr}",
                    preflight_passed=preflight_passed,
                    stdout=push_res.stdout,
                    stderr=push_res.stderr,
                )

            print(
                f"\033[92m[Git Publish] Successfully published changes to {config.remote}/{target_branch}!\033[0m"
            )
            _print_mr_pr_link(config.remote, target_branch, root
            )
            return GitPublishResult(
                success=True,
                action=config.action,
                branch=target_branch,
                message=f"Successfully published to {config.remote}/{target_branch}",
                preflight_passed=preflight_passed,
                stdout=push_res.stdout,
                stderr=push_res.stderr,
            )

    except Exception as e:
        return GitPublishResult(
            success=False,
            action=config.action,
            branch=target_branch,
            message=f"Execution error: {e!s}",
            preflight_passed=preflight_passed,
            stdout="",
            stderr=str(e),
        )

    return GitPublishResult(
        success=True,
        action=config.action,
        branch=target_branch,
        message="Operation completed",
        preflight_passed=preflight_passed,
        stdout="",
        stderr="",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Git Publish - Harness-Governed Git Automation Skill"
    )
    parser.add_argument(
        "action",
        nargs="?",
        default="push",
        choices=["push", "pull", "sync", "status"],
        help="Acción a realizar: push, pull, sync (pull + push), status",
    )
    parser.add_argument("-m", "--message", help="Mensaje de commit (requerido para push/sync)")
    parser.add_argument("-b", "--branch", help="Nombre de la rama objetivo")
    parser.add_argument(
        "-r", "--remote", default="origin", help="Remoto objetivo (default: origin)"
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Saltar comprobaciones preflight (usar con precaución)",
    )
    parser.add_argument(
        "--no-rebase",
        action="store_true",
        help="No usar --rebase al hacer pull",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        default=[],
        help="Rutas específicas a añadir al stage en lugar de 'git add .'",
    )
    parser.add_argument(
        "--tracked-only",
        action="store_true",
        help="Añadir solo archivos ya rastreados (git add -u)",
    )
    parser.add_argument(
        "--max-file-mb",
        type=float,
        default=25.0,
        help="Tamaño máximo permitido por archivo en MB antes de abortar (default: 25)",
    )
    parser.add_argument(
        "--allow-large",
        action="store_true",
        help="Permitir hacer stage de archivos que superen --max-file-mb",
    )

    args = parser.parse_args()
    workspace_root = harness_dir.parent

    config = GitPublishConfig(
        action=GitAction(args.action),
        message=args.message,
        branch=args.branch,
        remote=args.remote,
        skip_verify=args.no_verify,
        rebase=not args.no_rebase,
        paths=args.paths,
        tracked_only=args.tracked_only,
        max_file_mb=args.max_file_mb,
        allow_large=args.allow_large,
    )

    result = execute_git_publish(config, workspace_root)

    if not result.success:
        print(f"\n\033[91m[FAILURE] Git Publish Operation Failed:\033[0m {result.message}")
        if result.stderr:
            print(f"Details:\n{result.stderr}")
        sys.exit(1)
    else:
        if result.action == GitAction.STATUS:
            print(result.stdout)
        sys.exit(0)


if __name__ == "__main__":
    main()
