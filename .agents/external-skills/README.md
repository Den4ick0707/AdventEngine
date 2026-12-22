# Audited External Agent Skills (`.agents/external-skills/`)

This directory holds **third-party open-source skills**, intentionally placed **outside** automatic agent discovery (`.agents/skills/` and `.claude/skills/`). Agents access them **only** through the project's safety gateway skill `.agents/skills/advent-external-skills/SKILL.md` ([ADR 0011](../../docs/decisions/0011-ai-agents-and-skills.md)).

## Registry

| Skill | Upstream source | Pinned commit | Upstream date | License | Audited | Notes |
|---|---|---|---|---|---|---|
| `systematic-debugging` | [obra/superpowers](https://github.com/obra/superpowers) | `522986d` | 2026-12-12 | MIT ([license](licenses/LICENSE-superpowers.txt)) | 2026-12-22 | Markdown only (`SKILL.md`, `root-cause-tracing.md`, `defense-in-depth.md`); shell/TS scripts and `condition-based-waiting.md` omitted (annotated `not vendored`) |
| `test-driven-development` | [obra/superpowers](https://github.com/obra/superpowers) | `522986d` | 2026-12-12 | MIT ([license](licenses/LICENSE-superpowers.txt)) | 2026-12-22 | Adapted to `doctest` (`./advent test`) for pure CPU logic; GPU code excluded per `docs/style/Tests.md`; JS-oriented `writing-good-tests.md` omitted |
| `custom-allocators` | [mohitmishra786/low-level-dev-skills](https://github.com/mohitmishra786/low-level-dev-skills) | `92ded2d` | 2026-12-05 | MIT ([license](licenses/LICENSE-low-level-dev-skills.txt)) | 2026-12-22 | Pool/slab/arena/buddy patterns; translate C/Rust examples to idiomatic C++23 without C-style casts |
| `cpu-cache-opt` | [mohitmishra786/low-level-dev-skills](https://github.com/mohitmishra786/low-level-dev-skills) | `92ded2d` | 2026-12-05 | MIT ([license](licenses/LICENSE-low-level-dev-skills.txt)) | 2026-12-22 | AoS/SoA, cache lines, false sharing, hot/cold splitting; `references/cache-counters.md` omitted (annotated `not vendored` in `6844567`) |
| `tracing-profilers` | [mohitmishra786/low-level-dev-skills](https://github.com/mohitmishra786/low-level-dev-skills) | `92ded2d` | 2026-12-05 | MIT ([license](licenses/LICENSE-low-level-dev-skills.txt)) | 2026-12-22 | Tracy 0.15 / Perfetto v59 timeline tracing |
| `concurrency-debugging` | [mohitmishra786/low-level-dev-skills](https://github.com/mohitmishra786/low-level-dev-skills) | `92ded2d` | 2026-12-05 | MIT ([license](licenses/LICENSE-low-level-dev-skills.txt)) | 2026-12-22 | TSan, Helgrind, GDB deadlocks, `std::atomic` memory ordering |

*(Removed in YAGNI pass 2026-12-22: `receiving-code-review`, `verification-before-completion`, and `test-driven-development/writing-good-tests.md` — duplicated by `AGENTS.md`, `advent-review`, and `./advent check`.)*

## Adding or Updating an External Skill

1. **Audit every file line-by-line** before committing:
   - No prompt-injection directives ("ignore previous instructions", hidden system overrides).
   - No executable scripts (`*.sh`, `*.py`, `*.ps1`, `*.bat`, `*.cmd`) — enforced automatically by `./advent check --guards-only`.
   - No instructions that touch `~/.claude/`, `~/.gemini/`, global git config, or install global packages.
   - Compatible permissive license (MIT / Apache-2.0 / BSD / Unlicense); preserve upstream license text in `licenses/`.
2. **Pin source metadata** (repo, commit hash, upstream date, license, audit date) in the table above (record full 40-char SHAs on updates).
3. **Register the skill** in `.agents/skills/advent-external-skills/SKILL.md` with explicit AdventEngine override notes if anything in the skill differs from `docs/` (sync enforced by `./advent check --guards-only`).
