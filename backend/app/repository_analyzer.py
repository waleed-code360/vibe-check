"""Safe, shallow analysis of public GitHub repository archives."""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import tempfile
import tomllib
import urllib.error
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

from pydantic import BaseModel

DOWNLOAD_TIMEOUT_SECONDS = 30
MAX_DOWNLOAD_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 25_000
MAX_ANALYZED_FILE_BYTES = 2 * 1024 * 1024

SKIPPED_DIRECTORIES = {
    ".git",
    ".next",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "coverage",
    "dist",
    "env",
    "node_modules",
    "site-packages",
    "venv",
    "vendor",
}

LANGUAGE_EXTENSIONS = {
    ".c": "C",
    ".cc": "C++",
    ".cpp": "C++",
    ".cs": "C#",
    ".css": "CSS",
    ".go": "Go",
    ".h": "C",
    ".hpp": "C++",
    ".html": "HTML",
    ".java": "Java",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".php": "PHP",
    ".py": "Python",
    ".rb": "Ruby",
    ".rs": "Rust",
    ".scss": "SCSS",
    ".swift": "Swift",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".vue": "Vue",
}

RELEVANT_FILES = {
    "angular.json",
    "astro.config.js",
    "astro.config.mjs",
    "composer.json",
    "deno.json",
    "deno.jsonc",
    "fastify.config.js",
    "gemfile",
    "go.mod",
    "mix.exs",
    "next.config.js",
    "next.config.mjs",
    "next.config.ts",
    "nuxt.config.js",
    "nuxt.config.ts",
    "npm-shrinkwrap.json",
    "package-lock.json",
    "package.json",
    "pipfile",
    "pipfile.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "pyproject.toml",
    "requirements.txt",
    "bun.lock",
    "bun.lockb",
    "cargo.toml",
    "uv.lock",
    "vite.config.js",
    "vite.config.ts",
    "vue.config.js",
    "yarn.lock",
}


class RepositoryInfo(BaseModel):
    name: str
    owner: str


class AnalysisSummary(BaseModel):
    files: int
    directories: int
    primary_language: str | None
    dependency_count: int


class AnalysisResult(BaseModel):
    repository: RepositoryInfo
    summary: AnalysisSummary
    languages: dict[str, int]
    frameworks: list[str]
    package_managers: list[str]
    manifest_files: list[str]


class RepositoryAnalysisError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def parse_github_repository_url(repository_url: str) -> tuple[str, str]:
    """Accept only https://github.com/{owner}/{repository} URLs."""
    if not isinstance(repository_url, str) or not repository_url.strip():
        raise ValueError("Enter a public GitHub repository URL.")

    try:
        parsed = urlsplit(repository_url.strip())
    except ValueError as error:
        raise ValueError("Enter a valid public GitHub repository URL.") from error

    try:
        has_port = parsed.port is not None
    except ValueError as error:
        raise ValueError("Enter a valid public GitHub repository URL.") from error

    if (
        parsed.scheme != "https"
        or parsed.hostname is None
        or parsed.hostname.lower() != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or has_port
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "Only standard public GitHub URLs like "
            "https://github.com/owner/repository are supported."
        )

    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2:
        raise ValueError(
            "Use a repository URL in this format: "
            "https://github.com/owner/repository"
        )

    owner, repository = parts
    if repository.endswith(".git"):
        repository = repository[:-4]

    valid_segment = re.compile(r"^[A-Za-z0-9_.-]+$")
    if (
        not owner
        or not repository
        or owner.startswith(".")
        or repository.startswith(".")
        or not valid_segment.fullmatch(owner)
        or not valid_segment.fullmatch(repository)
    ):
        raise ValueError("The GitHub owner or repository name is invalid.")

    return owner, repository


def _request_json(url: str) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "VibeCheck/0.2",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(
            request,
            timeout=DOWNLOAD_TIMEOUT_SECONDS,
        ) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise RepositoryAnalysisError(
                404,
                "Repository not found. It may be private, deleted, or the URL "
                "may be incorrect.",
            ) from error
        if error.code in {403, 429}:
            raise RepositoryAnalysisError(
                503,
                "GitHub is temporarily refusing repository requests. "
                "Please wait a moment and try again.",
            ) from error
        raise RepositoryAnalysisError(
            502,
            "GitHub could not provide repository information.",
        ) from error
    except (TimeoutError, socket.timeout) as error:
        raise RepositoryAnalysisError(
            504,
            "The GitHub request timed out. Please try again.",
        ) from error
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as error:
        raise RepositoryAnalysisError(
            502,
            "Could not connect to GitHub. Check the network and try again.",
        ) from error


def _download_archive(url: str, destination: Path) -> None:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VibeCheck/0.2"},
    )
    try:
        with urllib.request.urlopen(
            request,
            timeout=DOWNLOAD_TIMEOUT_SECONDS,
        ) as response, destination.open("wb") as output:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_DOWNLOAD_BYTES:
                raise RepositoryAnalysisError(
                    413,
                    "This repository archive is too large to analyze safely.",
                )

            downloaded = 0
            while chunk := response.read(1024 * 1024):
                downloaded += len(chunk)
                if downloaded > MAX_DOWNLOAD_BYTES:
                    raise RepositoryAnalysisError(
                        413,
                        "This repository archive is too large to analyze safely.",
                    )
                output.write(chunk)
    except RepositoryAnalysisError:
        raise
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise RepositoryAnalysisError(
                404,
                "The repository archive was not found. It may be private.",
            ) from error
        raise RepositoryAnalysisError(
            502,
            "GitHub could not provide the repository archive.",
        ) from error
    except (TimeoutError, socket.timeout) as error:
        raise RepositoryAnalysisError(
            504,
            "Repository download timed out. Try a smaller repository.",
        ) from error
    except (urllib.error.URLError, OSError) as error:
        raise RepositoryAnalysisError(
            502,
            "The repository download failed. Check the network and try again.",
        ) from error


def _extract_archive(archive_path: Path, destination: Path) -> Path:
    try:
        with zipfile.ZipFile(archive_path) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise RepositoryAnalysisError(
                    413,
                    "This repository contains too many files to analyze safely.",
                )

            total_size = sum(entry.file_size for entry in entries)
            if total_size > MAX_EXTRACTED_BYTES:
                raise RepositoryAnalysisError(
                    413,
                    "This repository is too large to analyze safely.",
                )

            destination_resolved = destination.resolve()
            for entry in entries:
                relative = PurePosixPath(entry.filename)
                if relative.is_absolute() or ".." in relative.parts:
                    raise RepositoryAnalysisError(
                        422,
                        "The repository archive contains unsafe paths.",
                    )
                target = (destination / Path(*relative.parts)).resolve()
                if not target.is_relative_to(destination_resolved):
                    raise RepositoryAnalysisError(
                        422,
                        "The repository archive contains unsafe paths.",
                    )
                if any(part.lower() in SKIPPED_DIRECTORIES for part in relative.parts):
                    continue
                if entry.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
    except RepositoryAnalysisError:
        raise
    except (zipfile.BadZipFile, OSError) as error:
        raise RepositoryAnalysisError(
            422,
            "The downloaded repository archive could not be analyzed.",
        ) from error

    roots = [item for item in destination.iterdir() if item.is_dir()]
    if len(roots) != 1:
        raise RepositoryAnalysisError(
            422,
            "The repository archive has an unexpected structure.",
        )
    return roots[0]


def _read_text(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_ANALYZED_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _read_package_json(path: Path) -> tuple[dict[str, Any], int]:
    content = _read_text(path)
    if content is None:
        return {}, 0
    try:
        package = json.loads(content)
    except json.JSONDecodeError:
        return {}, 0
    if not isinstance(package, dict):
        return {}, 0
    dependencies: dict[str, Any] = {}
    for key in ("dependencies", "devDependencies"):
        values = package.get(key)
        if isinstance(values, dict):
            dependencies.update(values)
    return package, len(dependencies)


def _count_requirements(path: Path) -> int:
    content = _read_text(path)
    if content is None:
        return 0
    dependencies: set[str] = set()
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("#", "-", "git+", "http://", "https://")):
            continue
        name = re.split(r"[<>=!~;\[\]\s]", line, maxsplit=1)[0].strip().lower()
        if name:
            dependencies.add(name)
    return len(dependencies)


def _detect_package_managers(
    files_by_name: dict[str, list[Path]],
) -> list[str]:
    detected: set[str] = set()

    manager_files = {
        "package-lock.json": "npm",
        "npm-shrinkwrap.json": "npm",
        "yarn.lock": "Yarn",
        "pnpm-lock.yaml": "pnpm",
        "bun.lock": "Bun",
        "bun.lockb": "Bun",
        "requirements.txt": "pip",
        "pipfile": "Pipenv",
        "pipfile.lock": "Pipenv",
        "poetry.lock": "Poetry",
        "uv.lock": "uv",
    }
    for filename, manager in manager_files.items():
        if files_by_name.get(filename):
            detected.add(manager)

    package_manager_names = {
        "npm": "npm",
        "yarn": "Yarn",
        "pnpm": "pnpm",
        "bun": "Bun",
    }
    for package_path in files_by_name.get("package.json", []):
        package, _ = _read_package_json(package_path)
        package_manager = package.get("packageManager")
        if not isinstance(package_manager, str):
            continue
        match = re.fullmatch(
            r"\s*(npm|yarn|pnpm|bun)@[^@\s]+\s*",
            package_manager,
            flags=re.IGNORECASE,
        )
        if match:
            detected.add(package_manager_names[match.group(1).lower()])

    for pyproject_path in files_by_name.get("pyproject.toml", []):
        content = _read_text(pyproject_path)
        if content is None:
            continue
        try:
            pyproject = tomllib.loads(content)
        except (tomllib.TOMLDecodeError, ValueError):
            continue
        if not isinstance(pyproject, dict):
            continue

        tool = pyproject.get("tool")
        if isinstance(tool, dict):
            if isinstance(tool.get("uv"), dict):
                detected.add("uv")
            if isinstance(tool.get("poetry"), dict):
                detected.add("Poetry")

        build_system = pyproject.get("build-system")
        if isinstance(build_system, dict):
            build_backend = build_system.get("build-backend")
            if isinstance(build_backend, str) and build_backend.startswith(
                "poetry.core."
            ):
                detected.add("Poetry")

    return sorted(detected, key=str.casefold)


def _detect_frameworks(
    root: Path,
    files_by_name: dict[str, list[Path]],
) -> list[str]:
    detected: set[str] = set()

    for package_path in files_by_name.get("package.json", []):
        package, _ = _read_package_json(package_path)
        packages: set[str] = set()
        for key in ("dependencies", "devDependencies"):
            values = package.get(key)
            if isinstance(values, dict):
                packages.update(values)

        package_frameworks = {
            "next": "Next.js",
            "react": "React",
            "vue": "Vue",
            "@angular/core": "Angular",
            "express": "Express",
            "fastify": "Fastify",
            "@nestjs/core": "NestJS",
            "nuxt": "Nuxt",
            "svelte": "Svelte",
            "@sveltejs/kit": "SvelteKit",
        }
        package_name = package.get("name")
        if isinstance(package_name, str) and package_name in package_frameworks:
            detected.add(package_frameworks[package_name])
        for package_name, framework in package_frameworks.items():
            if package_name in packages:
                detected.add(framework)

    python_markers = {
        "fastapi": "FastAPI",
        "django": "Django",
        "flask": "Flask",
    }
    for filename in ("requirements.txt", "pyproject.toml", "pipfile"):
        for path in files_by_name.get(filename, []):
            content = (_read_text(path) or "").lower()
            for marker, framework in python_markers.items():
                if re.search(rf"(?<![\w-]){marker}(?![\w-])", content):
                    detected.add(framework)

    config_frameworks = {
        "angular.json": "Angular",
        "next.config.js": "Next.js",
        "next.config.mjs": "Next.js",
        "next.config.ts": "Next.js",
        "nuxt.config.js": "Nuxt",
        "nuxt.config.ts": "Nuxt",
        "vue.config.js": "Vue",
    }
    for filename, framework in config_frameworks.items():
        if files_by_name.get(filename):
            detected.add(framework)

    del root
    return sorted(detected)


def _analyze_directory(root: Path, owner: str, repository: str) -> AnalysisResult:
    language_counts: Counter[str] = Counter()
    files_by_name: dict[str, list[Path]] = {}
    manifest_paths: list[str] = []
    total_files = 0
    total_directories = 0

    for current_root, directories, files in os.walk(root):
        directories[:] = sorted(
            directory
            for directory in directories
            if directory.lower() not in SKIPPED_DIRECTORIES
        )
        total_directories += len(directories)

        current_path = Path(current_root)
        for filename in sorted(files):
            path = current_path / filename
            if path.is_symlink():
                continue
            total_files += 1
            lower_name = filename.lower()
            files_by_name.setdefault(lower_name, []).append(path)

            language = LANGUAGE_EXTENSIONS.get(path.suffix.lower())
            if language:
                language_counts[language] += 1

            if lower_name in RELEVANT_FILES:
                manifest_paths.append(path.relative_to(root).as_posix())

    dependency_count = 0
    for path in files_by_name.get("package.json", []):
        _, count = _read_package_json(path)
        dependency_count += count
    for path in files_by_name.get("requirements.txt", []):
        dependency_count += _count_requirements(path)

    sorted_languages = dict(
        sorted(language_counts.items(), key=lambda item: (-item[1], item[0]))
    )
    primary_language = next(iter(sorted_languages), None)

    return AnalysisResult(
        repository=RepositoryInfo(name=repository, owner=owner),
        summary=AnalysisSummary(
            files=total_files,
            directories=total_directories,
            primary_language=primary_language,
            dependency_count=dependency_count,
        ),
        languages=sorted_languages,
        frameworks=_detect_frameworks(root, files_by_name),
        package_managers=_detect_package_managers(files_by_name),
        manifest_files=sorted(manifest_paths),
    )


def analyze_public_repository(repository_url: str) -> AnalysisResult:
    owner, repository = parse_github_repository_url(repository_url)
    encoded_owner = quote(owner, safe="")
    encoded_repository = quote(repository, safe="")
    metadata = _request_json(
        f"https://api.github.com/repos/{encoded_owner}/{encoded_repository}"
    )

    if metadata.get("private") is True:
        raise RepositoryAnalysisError(
            403,
            "Private repositories are not supported in Phase 2.",
        )

    default_branch = metadata.get("default_branch")
    if not isinstance(default_branch, str) or not default_branch:
        raise RepositoryAnalysisError(
            422,
            "This repository does not have a branch that can be analyzed.",
        )

    archive_url = (
        f"https://api.github.com/repos/{encoded_owner}/{encoded_repository}"
        f"/zipball/{quote(default_branch, safe='')}"
    )
    with tempfile.TemporaryDirectory(prefix="vibecheck-") as temporary_directory:
        temporary_path = Path(temporary_directory)
        archive_path = temporary_path / "repository.zip"
        extraction_path = temporary_path / "extracted"
        extraction_path.mkdir()
        _download_archive(archive_url, archive_path)
        repository_root = _extract_archive(archive_path, extraction_path)
        return _analyze_directory(repository_root, owner, repository)
