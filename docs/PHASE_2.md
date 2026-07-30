# Phase 2 scope

Phase 2 adds public GitHub repository loading and basic repository analysis.

## Included

- Strict standard GitHub repository URL validation
- Public default-branch archive download
- Temporary storage with automatic cleanup
- Download, extracted-size, entry-count, file-read, and timeout limits
- Safe ZIP extraction and ignored generated/vendor directories
- File and directory counts
- Extension-based language counts and primary-language detection
- Recursive manifest-based framework and package-manager detection
  - Node: npm, Yarn, pnpm, and Bun lockfiles plus `packageManager` metadata
  - Python: pip, Pipenv, Poetry, and uv lockfiles plus supported
    `pyproject.toml` metadata
  - Multiple package managers can be returned for monorepos
- Node and requirements.txt dependency counts
- Real frontend loading, error, and Project Overview states

## Explicitly excluded

- AI or LLM integrations
- Authentication and private repositories
- Database storage
- Code execution, dependency installation, or builds
- Vulnerability scanning
- AST parsing, architecture/dependency graphs, code Q&A, or health scores
