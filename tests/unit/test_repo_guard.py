from pathlib import Path

from scripts.repo_guard import (
    MAX_FILE_BYTES,
    MAX_REPO_BYTES,
    check_branches,
    check_large_files,
    check_repo_size,
    main,
)


def test_check_branches_accepts_only_main() -> None:
    """Only a single local branch named 'main' is allowed."""
    assert check_branches(["main"]) == []
    assert check_branches(["master"]) != []
    assert check_branches(["main", "feature"]) != []
    assert check_branches([]) != []


def test_check_large_files_allows_fonts_and_rejects_large_files(tmp_path: Path) -> None:
    """Files over 500 KB fail unless they are WOFF2 fonts under app/web/static/fonts."""
    small = tmp_path / "small.txt"
    small.write_bytes(b"a" * 100)

    big = tmp_path / "big.bin"
    big.write_bytes(b"a" * (MAX_FILE_BYTES + 1))

    font_dir = tmp_path / "app" / "web" / "static" / "fonts"
    font_dir.mkdir(parents=True)
    font = font_dir / "newsreader.woff2"
    font.write_bytes(b"a" * (MAX_FILE_BYTES + 1))

    assert check_large_files(tmp_path, [Path("small.txt")]) == []
    assert check_large_files(tmp_path, [Path("app/web/static/fonts/newsreader.woff2")]) == []
    errors = check_large_files(tmp_path, [Path("big.bin")])
    assert len(errors) == 1
    assert "big.bin" in errors[0]


def test_check_repo_size_enforces_9mb_limit() -> None:
    """Repo size must stay at or below 9 MB."""
    assert check_repo_size(MAX_REPO_BYTES) == []
    assert check_repo_size(MAX_REPO_BYTES + 1) != []


def test_repo_guard_passes_on_current_repo() -> None:
    """Live repo guard passes on the repository."""
    assert main() == 0
