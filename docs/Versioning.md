# Версіонування і релізи

Рішення — [ADR 0008](decisions/0008-versioning.md).

## Формат версії: SemVer

```
MAJOR.MINOR.PATCH        наприклад 1.4.2
MAJOR.MINOR.PATCH-pre.N  наприклад 0.3.0-alpha.1
```

| Частина | Збільшується, коли… | Приклад |
|---|---|---|
| `MAJOR` | Зламано публічний API рушія: гра, що збиралась зі старою версією, перестане збиратися | `1.4.2` → `2.0.0` |
| `MINOR` | Нові можливості, сумісні зі старим кодом | `1.4.2` → `1.5.0` |
| `PATCH` | Лише виправлення багів, без нових можливостей | `1.4.2` → `1.4.3` |
| `-alpha.N` / `-beta.N` / `-rc.N` | Попередня версія перед релізом | `1.5.0-rc.1` |

**Публічний API** — усе в `engine/include/advent/`. Зміни в `engine/src/`, тестах, документації,
CI самі по собі версію API не ламають.

### Етап `0.x` — зараз

Поки рушій у ранній розробці, версія — `0.MINOR.PATCH`:
- `MINOR` збільшується за **будь-яких** суттєвих змін, **включно з такими, що ламають API**;
- `PATCH` — виправлення;
- `1.0.0` — коли API стабільний і на рушії можна робити гру без постійних переробок.

## Звідки береться версія

**Єдине джерело правди** — `project(AdventEngine VERSION x.y.z)` у кореневому `CMakeLists.txt`.
З нього CMake генерує заголовок `advent/core/Version.hpp` (`kEngineVersion`, `kEngineVersionString`).
Номер версії вручну ніде більше не пишемо.

## Як версія пов'язана з комітами

Тип коміту (див. [GitWorkflow.md](GitWorkflow.md)) підказує, яку частину версії збільшувати
в наступному релізі:

| У релізі є… | Після 1.0 | На етапі 0.x |
|---|---|---|
| `BREAKING CHANGE` або `feat!:` | `MAJOR` | `MINOR` |
| `feat` | `MINOR` | `MINOR` |
| Лише `fix`, `perf` | `PATCH` | `PATCH` |
| `build`, `vendor` | за впливом (`MINOR`/`PATCH`) | за впливом (`MINOR`/`PATCH`) |
| Лише `docs`, `ci`, `test`, `chore`, `refactor` | реліз не потрібен | реліз не потрібен |

## CHANGELOG.md

Формат — [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/). Записи — **українською**,
для людей, а не копія комітів.

- Кожен PR, що змінює поведінку рушія (`feat`, `fix`, `perf`, ламання API), додає рядок у розділ
  `## [Unreleased]` — у чеклісті PR є відповідний пункт.
- Групи: **Додано**, **Змінено**, **Виправлено**, **Видалено**, **Застаріле**, **Безпека**. (У `./advent changelog --all` додатково виводиться чернетка **Інфраструктура** для `build`/`ci`/`docs`/`vendor`/`chore`/`test`.)
- Ламання API — обов'язково з позначкою **⚠️** і поясненням, як оновити код.

## Як випустити реліз

1. У `dev`: розділ `## [Unreleased]` у `CHANGELOG.md` перейменувати на `## [x.y.z] — РРРР-ММ-ДД`,
   над ним створити новий порожній `## [Unreleased]`.
2. Оновити версію в `project(... VERSION x.y.z)`.
3. Коміт: `chore(release): x.y.z`.
4. PR `dev` → `main` (зливати **лише через Create a merge commit**, НЕ Squash!), після злиття — тег на коміт у `main`:
   ```bash
   git checkout main && git pull origin main
   git tag -a vx.y.z -m "AdventEngine x.y.z"
   git push origin vx.y.z
   ```
5. `.github/workflows/release.yml` автоматично:
   - перевіряє формат SemVer, належність тегу до `origin/main`, збіг базової версії з `CMakeLists.txt` і непорожній розділ у `CHANGELOG.md`;
   - збирає й тестує Release-архіви на Linux x64, macOS arm64 і Windows x64 (із smoke-тестом `advent_sandbox --info`);
   - додає `THIRD_PARTY_LICENSES.txt`, генерує `SHA256SUMS.txt` і створює GitHub Release з описом із `CHANGELOG.md`.

Теги — лише в `main`, формат `v` + версія: `v0.1.0`, `v1.0.0-rc.1`.
Для pre-release тегів (наприклад, `v0.3.0-alpha.1`) `CMakeLists.txt` зберігає числову версію `0.3.0` (CMake не підтримує суфікс `-alpha`), а в `CHANGELOG.md` очікується повний заголовок `## [0.3.0-alpha.1]` (реліз автоматично позначається як Pre-release).

## Виправлення для вже випущеної версії (hotfix)

Якщо в `main` критичний баг, а в `dev` вже є незавершена робота:
1. Гілка `fix/<назва>` від `main`.
2. PR у `main` (із проходженням усіх перевірок CI) → патч-версія `x.y.(z+1)` і тег у `main`.
3. Той самий фікс злити в `dev` (merge `main` → `dev`).
