---
name: advent-release
description: >-
  Step-by-step release procedure for AdventEngine using SemVer, CHANGELOG.md,
  dev-to-main merge, annotated git tags, and release.yml verification. Use when
  preparing or cutting a new engine version.
---

# AdventEngine Release Workflow

Source of truth: `docs/Versioning.md` and `docs/decisions/0008-versioning.md`.

## Procedure

1. **Determine version (`0.MINOR.PATCH` pre-1.0, SemVer):**
   - Inspect commits since last tag (`git log <last-tag>..dev --oneline`) and `CHANGELOG.md` `[Unreleased]`.
   - Remember `project(AdventEngine VERSION x.y.z)` in root `CMakeLists.txt` is the **only** place the version number is stored.
2. **Prepare release commit on a branch from `dev` (or directly via PR into `dev`):**
   - In `CHANGELOG.md`: rename `## [Unreleased]` to `## [x.y.z] — YYYY-MM-DD` (Ukrainian entries) and add a new empty `## [Unreleased]` section above it.
   - Update `project(AdventEngine VERSION x.y.z)` in `CMakeLists.txt`.
   - Run full verification (`./advent format --check`, `./advent build --fresh`, `./advent test`, `./advent docs --strict`).
   - Commit as `chore(release): x.y.z` (no `Co-Authored-By:`), PR into `dev`, ensure CI is green.
3. **Merge `dev` → `main`:**
   - Open PR from `dev` to `main` titled `chore(release): x.y.z`.
   - Wait for all 6 required CI checks to pass.
   - Merge using **Create a merge commit** (NEVER Squash, so `dev` and `main` stay synchronized).
4. **Tag and verify GitHub Release:**
   - On the merged commit in `main`:
     ```bash
     git checkout main && git pull origin main
     git tag -a vx.y.z -m "AdventEngine x.y.z"
     git push origin vx.y.z
     ```
   - Watch `.github/workflows/release.yml` build Linux x64, macOS arm64, and Windows x64 archives, bundle `THIRD_PARTY_LICENSES.txt`, and publish the GitHub Release with notes from `CHANGELOG.md`.
5. **Hotfix flow** (critical fix on `main` while `dev` has unfinished work): follow `docs/Versioning.md` (`fix/*` from `main` → PR to `main` → patch tag → merge `main` back into `dev`).
