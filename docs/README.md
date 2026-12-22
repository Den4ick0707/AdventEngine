# Документація AdventEngine

Тут зібрано правила команди, рішення та довідник рушія.
Ці сторінки також входять до HTML-документації, яку генерує Doxygen (разом зі списком класів і файлів).

**Новий учасник?** Почни з [Tooling.md](Tooling.md) (налаштування) → [style/](style/README.md) → [GitWorkflow.md](GitWorkflow.md).

## Правила команди

| Документ | Про що |
|---|---|
| [style/](style/README.md) | Стиль коду і файлів: [C++](style/Cpp.md), [CMake](style/CMake.md), [шейдери](style/Shaders.md), [тести](style/Tests.md), [ресурси](style/Assets.md) |
| [GitWorkflow.md](GitWorkflow.md) | Гілки, коміти, pull request-и, issues, захист гілок |
| [Versioning.md](Versioning.md) | SemVer, [CHANGELOG.md](../CHANGELOG.md), як випустити реліз |
| [Tooling.md](Tooling.md) | Встановлення інструментів, git-хуки, Neovim, Xcode, ШІ-агенти |
| [Cli.md](Cli.md) | Команда `./advent`: setup, doctor, format, new, docs, build, check… |
| [Documentation.md](Documentation.md) | Як писати документацію, еталонні шаблони та генерація HTML |

## Рушій

| Документ | Про що |
|---|---|
| [Roadmap.md](Roadmap.md) | Дорожня карта розвитку рушія за фазами (`v0.2.0` → `v1.0.0`) |
| [Building.md](Building.md) | Збірка на Linux / macOS / Windows, пресети, опції CMake |
| [Architecture.md](Architecture.md) | Папки, цілі збірки, модулі рушія |
| [Libraries.md](Libraries.md) | Сторонні бібліотеки: правила використання в коді |
| [vendor/README.md](../vendor/README.md) | Версії бібліотек і наші правки в них |

## Рішення та проєктування

| Документ | Про що |
|---|---|
| [decisions/README.md](decisions/README.md) | Журнал архітектурних рішень (ADR): що і **чому** ми обрали |
| [design/README.md](design/README.md) | Дизайн-специфікації підсистем (RFC) та огляди завершених модулів |

Готові шаблони лежать у `docs/templates/` (документи: `doc.md`, `spec.md`, `module_overview.md`, `credits.md`; еталонні шаблони C++/GLSL/CMake для ручного створення: `docs/templates/cpp/`).

## Матриця єдиного джерела правди (SSOT)

Кожен факт описується **в одному місці**, інші документи й інструкції ШІ-агентів лише посилаються на нього. Розбіжність між конфігом/кодом і поясненням у `docs/` — це баг документа.

| Область | Єдине джерело правди (SSOT) | Автоматична перевірка |
|---|---|---|
| Форматування C++ і CMake | `.clang-format`, `.cmake-format.yaml`, `.editorconfig` | `pre-commit`, `./advent format --check`, CI |
| Статичний аналіз і назви C++ | `.clang-tidy` | `./advent lint --all -W`, `./advent check`, CI |
| Пресети й опції збірки | `CMakePresets.json`, `CMakeLists.txt`, `cmake/*.cmake` | `./advent build -W`, CI (3 ОС) |
| Версія рушія та історія змін | `project(AdventEngine VERSION ...)` у `CMakeLists.txt`, [CHANGELOG.md](../CHANGELOG.md) | `release.yml`, `tools/tests/` |
| Реєстр `vendor/` і патчі | [vendor/README.md](../vendor/README.md) | `./advent check --guards-only` |
| Ліцензії поставки | `THIRD_PARTY_LICENSES.md` | `release.yml`, drift-тест у `tools/tests/` |
| Ліміти файлів, ресурси та кінці рядків | `.gitattributes`, `.gitignore`, [ADR 0007](decisions/0007-asset-storage.md) | `pre-commit`, `./advent check --guards-only` |
| Коміти, PR і AI-атрибуція | `tools/advent/checks.py` + [GitWorkflow.md](GitWorkflow.md) | `commit-msg`, `ci.yml`, `pr-title.yml` |
| Правила гілок і тегів GitHub | `tools/setup_github.py` | Drift-тест у `tools/tests/` |
| Архітектурні рішення та контракти | [decisions/README.md](decisions/README.md) (ADR), [design/README.md](design/README.md) (specs) | `./advent check --guards-only`, `./advent docs --strict` |
| Управління ШІ-агентами | `AGENTS.md`, `engine/AGENTS.md`, `tools/AGENTS.md`, `.claude/settings.json` | `./advent check --guards-only` |
