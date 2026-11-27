"""Repository guard: enforces size, branch count, and per-file size limits."""

from __future__ import annotations

import shutil
import subprocess  # noqa: S404
import sys
from pathlib import Path

MAX_REPO_BYTES = 9 * 1024 * 1024
MAX_FILE_BYTES = 500 * 1024
FONT_DIR = Path("app/web/static/fonts")


def _run_git(args: list[str], cwd: Path) -> bytes:
    """Run a git subcommand with a resolved executable and return stdout bytes."""
    git_bin = shutil.which("git")
    if git_bin is None:
        raise RuntimeError("git executable not found on PATH")
    result = subprocess.run(  # noqa: S603
        [git_bin, *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )
    return result.stdout


def list_local_branches(repo_root: Path) -> list[str]:
    """Return local branch names in refs/heads."""
    raw = _run_git(["for-each-ref", "--format=%(refname:short)", "refs/heads"], repo_root)
    return [line for line in raw.decode("utf-8").splitlines() if line.strip()]


def list_tracked_files(repo_root: Path) -> list[Path]:
    """Return tracked file paths relative to repo_root."""
    raw = _run_git(["ls-files", "-z"], repo_root)
    return [Path(item) for item in raw.decode("utf-8").split("\0") if item]


def compute_repo_bytes(repo_root: Path, tracked_files: list[Path]) -> int:
    """Return total byte size of .git plus all tracked files."""
    git_dir = repo_root / ".git"
    git_bytes = sum(p.stat().st_size for p in git_dir.rglob("*") if p.is_file())
    tracked_bytes = sum(
        (repo_root / rel).stat().st_size for rel in tracked_files if (repo_root / rel).is_file()
    )
    return git_bytes + tracked_bytes


def check_branches(branches: list[str]) -> list[str]:
    """Verify exactly one local branch exists and it is named 'main'."""
    if branches != ["main"]:
        return [f"Expected only local branch ['main'], found: {branches}"]
    return []


def check_repo_size(total_bytes: int) -> list[str]:
    """Verify total repository size stays within the 9 MB safety margin."""
    if total_bytes > MAX_REPO_BYTES:
        mb = total_bytes / (1024 * 1024)
        return [f"Repo size {mb:.2f} MB exceeds 9.00 MB limit ({total_bytes} bytes)"]
    return []


def _is_allowed_font(rel_path: Path) -> bool:
    """Return True if path is a WOFF2 font inside app/web/static/fonts."""
    return rel_path.suffix == ".woff2" and rel_path.parent == FONT_DIR


def check_large_files(repo_root: Path, tracked_files: list[Path]) -> list[str]:
    """Verify no tracked non-font file exceeds 500 KB."""
    errors: list[str] = []
    for rel in tracked_files:
        full_path = repo_root / rel
        if not full_path.is_file() or _is_allowed_font(rel):
            continue
        size = full_path.stat().st_size
        if size > MAX_FILE_BYTES:
            kb = size / 1024
            errors.append(f"Tracked file {rel.as_posix()} is {kb:.1f} KB (limit 500 KB)")
    return errors


def main(repo_root: Path | None = None) -> int:
    """Run all repository guard checks; return 0 on pass, 1 on failure."""
    root = repo_root if repo_root is not None else Path(__file__).resolve().parent.parent
    branches = list_local_branches(root)
    tracked = list_tracked_files(root)
    total_bytes = compute_repo_bytes(root, tracked)

    errors = [
        *check_branches(branches),
        *check_repo_size(total_bytes),
        *check_large_files(root, tracked),
    ]
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    mb = total_bytes / (1024 * 1024)
    print(f"repo_guard OK: branch=['main'], tracked={len(tracked)}, size={mb:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
