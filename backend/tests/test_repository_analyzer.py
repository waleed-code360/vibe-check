import json
import zipfile
from pathlib import Path

import pytest

from app.repository_analyzer import (
    _analyze_directory,
    _extract_archive,
    parse_github_repository_url,
)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/facebook/react", ("facebook", "react")),
        ("https://github.com/vercel/next.js/", ("vercel", "next.js")),
        ("https://github.com/owner/repository.git", ("owner", "repository")),
    ],
)
def test_parse_valid_github_url(url: str, expected: tuple[str, str]) -> None:
    assert parse_github_repository_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://github.com/owner/repository",
        "https://gitlab.com/owner/repository",
        "https://github.com/owner",
        "https://github.com/owner/repository/issues",
        "https://github.com/owner/repository?tab=readme",
    ],
)
def test_rejects_unsupported_urls(url: str) -> None:
    with pytest.raises(ValueError):
        parse_github_repository_url(url)


def test_analyzes_real_fixture_without_executing_files(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "page.tsx").write_text("export default 1", encoding="utf-8")
    (tmp_path / "src" / "api.py").write_text("print('never run')", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "ignored.js").write_text("", encoding="utf-8")
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "dependencies": {"next": "1", "react": "1"},
                "devDependencies": {"typescript": "1"},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text(
        "fastapi==1\nuvicorn>=1\n# ignored\n-r extra.txt\n",
        encoding="utf-8",
    )

    result = _analyze_directory(tmp_path, "owner", "repository")

    assert result.summary.files == 5
    assert result.summary.directories == 1
    assert result.summary.primary_language == "Python"
    assert result.summary.dependency_count == 5
    assert result.languages == {"Python": 1, "TypeScript": 1}
    assert result.frameworks == ["FastAPI", "Next.js", "React"]
    assert result.package_managers == ["npm", "pip"]
    assert result.manifest_files == [
        "package-lock.json",
        "package.json",
        "requirements.txt",
    ]


def test_rejects_zip_path_traversal(tmp_path: Path) -> None:
    archive_path = tmp_path / "unsafe.zip"
    destination = tmp_path / "output"
    destination.mkdir()
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../outside.txt", "unsafe")

    with pytest.raises(Exception, match="unsafe paths"):
        _extract_archive(archive_path, destination)


def test_detects_package_managers_recursively_without_duplicates(
    tmp_path: Path,
) -> None:
    frontend = tmp_path / "apps" / "frontend"
    backend = tmp_path / "services" / "backend"
    frontend.mkdir(parents=True)
    backend.mkdir(parents=True)

    (frontend / "package.json").write_text(
        json.dumps({"packageManager": "bun@1.2.3"}),
        encoding="utf-8",
    )
    (frontend / "bun.lock").write_text("", encoding="utf-8")
    (backend / "uv.lock").write_text("", encoding="utf-8")
    (backend / "pyproject.toml").write_text(
        "[tool.uv]\ndefault-groups = ['dev']\n",
        encoding="utf-8",
    )

    result = _analyze_directory(tmp_path, "owner", "monorepo")

    assert result.package_managers == ["Bun", "uv"]
    assert result.manifest_files == [
        "apps/frontend/bun.lock",
        "apps/frontend/package.json",
        "services/backend/pyproject.toml",
        "services/backend/uv.lock",
    ]


@pytest.mark.parametrize(
    ("package_manager", "expected"),
    [
        ("npm@11.0.0", ["npm"]),
        ("yarn@4.0.0", ["Yarn"]),
        ("pnpm@10.0.0", ["pnpm"]),
        ("bun@1.2.0", ["Bun"]),
        ("unknown@1.0.0", []),
    ],
)
def test_detects_package_json_package_manager_field(
    tmp_path: Path,
    package_manager: str,
    expected: list[str],
) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"packageManager": package_manager}),
        encoding="utf-8",
    )

    result = _analyze_directory(tmp_path, "owner", "repository")

    assert result.package_managers == expected


def test_detects_lockfile_managers_and_pyproject_metadata(
    tmp_path: Path,
) -> None:
    for filename in (
        "package-lock.json",
        "npm-shrinkwrap.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "bun.lockb",
        "requirements.txt",
        "Pipfile.lock",
        "poetry.lock",
    ):
        (tmp_path / filename).write_text("", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        "[tool.poetry]\nname = 'example'\n",
        encoding="utf-8",
    )

    result = _analyze_directory(tmp_path, "owner", "repository")

    assert result.package_managers == [
        "Bun",
        "npm",
        "pip",
        "Pipenv",
        "pnpm",
        "Poetry",
        "Yarn",
    ]


def test_package_json_alone_does_not_imply_npm(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"express": "1"}}),
        encoding="utf-8",
    )

    result = _analyze_directory(tmp_path, "owner", "repository")

    assert result.package_managers == []
