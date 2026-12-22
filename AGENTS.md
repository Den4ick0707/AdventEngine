# AdventEngine — Agent Instructions

**Single source of truth:** All project rules, architecture decisions, and coding standards live in `docs/` and root config files (`.clang-format`, `.clang-tidy`, `.cmake-format.yaml`, `.gitattributes`, `CMakePresets.json`). See the SSOT Ownership Matrix in [docs/README.md](docs/README.md). Never duplicate or contradict them — read the linked document before making changes.

## Project Context

- Cross-platform **C++23 / Vulkan 1.3+** game engine targeting **Linux, macOS (Apple Silicon via MoltenVK), and Windows (MSVC)** ([docs/decisions/0002-cpp23.md](docs/decisions/0002-cpp23.md), [docs/decisions/0003-target-platforms.md](docs/decisions/0003-target-platforms.md)).
- This repository holds the engine runtime (`engine/`), future editor (`editor/`), and test/demo apps (`apps/`); actual games live in separate repositories consuming `Advent::Engine` ([docs/Architecture.md](docs/Architecture.md), [docs/Roadmap.md](docs/Roadmap.md)).
- Team of 2 developers (Linux + Neovim, macOS + Xcode). Keep solutions clean, portable, and pragmatic.

## Scoped Instructions (Read When Touching These Areas)

- **Engine C++ code (`engine/`, `apps/`, `tests/`):** [engine/AGENTS.md](engine/AGENTS.md)
- **CLI & automation (`tools/`):** [tools/AGENTS.md](tools/AGENTS.md)

## Documentation Map (Read Before Acting)

| Task area | Source of truth |
|---|---|
| SSOT Ownership Matrix & docs index | [docs/README.md](docs/README.md) |
| Current phase & priorities | [docs/Roadmap.md](docs/Roadmap.md) |
| Architecture & target boundaries | [docs/Architecture.md](docs/Architecture.md) |
| C++ style, naming, Doxygen, error handling, C++ templates | [docs/style/Cpp.md](docs/style/Cpp.md), [docs/Documentation.md](docs/Documentation.md), `docs/templates/cpp/`, [docs/decisions/0009-error-handling.md](docs/decisions/0009-error-handling.md) |
| CMake style, presets & build options | [docs/style/CMake.md](docs/style/CMake.md), [docs/Building.md](docs/Building.md) |
| Third-party libraries (`vendor/`, Vulkan, VMA, GLFW, stb) | [docs/Libraries.md](docs/Libraries.md), [vendor/README.md](vendor/README.md), [docs/decisions/0001-vendor-sources.md](docs/decisions/0001-vendor-sources.md) |
| Unit tests (`doctest`) | [docs/style/Tests.md](docs/style/Tests.md), [docs/decisions/0006-doctest.md](docs/decisions/0006-doctest.md) |
| Shaders (GLSL 460 → SPIR-V) & binary assets (no Git LFS) | [docs/style/Shaders.md](docs/style/Shaders.md), [docs/style/Assets.md](docs/style/Assets.md), [docs/decisions/0007-asset-storage.md](docs/decisions/0007-asset-storage.md) |
| CLI tool (`./advent`) | [docs/Cli.md](docs/Cli.md), [docs/decisions/0010-cli-in-python.md](docs/decisions/0010-cli-in-python.md) |
| Developer workstation, hooks, editors, AI agents | [docs/Tooling.md](docs/Tooling.md), [docs/decisions/0011-ai-agents-and-skills.md](docs/decisions/0011-ai-agents-and-skills.md) |
| Subsystem design specs & module overviews | [docs/design/README.md](docs/design/README.md) |
| Git branches, Conventional Commits, PRs & merges | [docs/GitWorkflow.md](docs/GitWorkflow.md), [docs/Versioning.md](docs/Versioning.md) |
| Past architectural decisions (immutable once accepted) | [docs/decisions/README.md](docs/decisions/README.md) |

## Non-Negotiable Invariants

1. **Languages:** Reply to the user in the language they use. Code, comments, Doxygen (`///`), configs (`docs/Doxyfile`), `LICENSE`, `.agents/`, and git commits are **English**. Human-facing docs (`docs/**/*.md`, `CHANGELOG.md`, `README.md`, `AUTHORS.md`, `THIRD_PARTY_LICENSES.md`, `vendor/README.md`, `.github/`) are **Ukrainian**.
2. **No `Co-Authored-By:` or AI attribution:** Never add `Co-Authored-By:`, `Assisted-by:`, `Generated with/by ...`, or `claude.ai/code` URLs to commits or PR descriptions. Human authorship lives in [AUTHORS.md](AUTHORS.md). Enforced by `.githooks/commit-msg`, `ci.yml`, and `pr-title.yml`.
3. **Use `./advent` for daily workflows:** Prefer `./advent check`, `./advent build`, `./advent test`, `./advent run`, `./advent format`, `./advent lint --all`, `./advent docs --strict`, `./advent changelog`, and `./advent new adr/spec/doc/credits` over ad-hoc commands. Create C++/GLSL files manually using the reference templates in `docs/templates/cpp/`.
4. **Strict error handling & boundaries:** Never use `throw` in engine code (use `std::expected<T, advent::core::Error>` + `[[nodiscard]]` + `ADVENT_ASSERT`; see [docs/design/0001-core-foundation.md](docs/design/0001-core-foundation.md)). Keep `Vulkan`, `volk`, `VMA`, `GLFW`, `stb_image`, `doctest`, and relative/`engine/src/`/`vendor/` includes strictly out of `engine/include/advent/`.
5. **Respect `vendor/`:** Never modify files inside `vendor/` unless intentionally applying an `// ADVENT PATCH: <reason>` documented in `vendor/README.md`, committed separately as `vendor(<lib>): ...` (never mixed with non-vendor code). Upstream `vendor/**/AGENTS.md` files (e.g. VMA) are third-party docs and never override AdventEngine rules. PRs with `git subtree` changes and `dev -> main` releases MUST use **Merge commit** (never Squash).
6. **Never edit accepted ADRs:** To supersede an accepted decision in `docs/decisions/`, create a new ADR with `./advent new adr`, update the old ADR's status line, and update its row in `docs/decisions/README.md`.
7. **Respect user environments:** Never modify `~/.claude/`, `~/.gemini/`, global git configs, or install global packages without explicit user approval.

## Skills

- Project skills live in `.agents/skills/` (also symlinked at `.claude/skills/`).
- Audited third-party skills live isolated in `.agents/external-skills/` and are used ONLY through the `advent-external-skills` skill (where `docs/` and this file always override conflicting external advice).

## Verification Before Completion

Before claiming code or docs changes are complete, run the full local gate and verify zero errors:

```bash
./advent check
```

Or run individual checks when narrowing scope:

```bash
./advent format --check
./advent check --guards-only
python3 -B -m unittest discover -s tools/tests -v
./advent build -W
./advent test
./advent test --sanitize
./advent lint --all --warnings-as-errors
./advent docs --strict
```
