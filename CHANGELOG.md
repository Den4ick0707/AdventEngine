# Журнал змін

Усі помітні зміни AdventEngine. Формат — [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/),
версії — [SemVer](https://semver.org/lang/uk/). Правила — [docs/Versioning.md](docs/Versioning.md).

## [Unreleased]

### Додано

- Команда `./advent check` (повний перед-PR gate і режим `--guards-only` для CI) та `./advent changelog` для генерації чернеток `CHANGELOG.md` із Conventional Commits.
- Модуль `tools/advent/checks.py` із жорсткими перевірками репозиторію: валідація LFS-pointerів, блокування вихідних файлів (`.blend`, `.psd`, `.kra`, `.spp`), контроль `snake_case` у папках ресурсів, заборона `throw` та приватних заголовків у `engine/include/`, перевірка битих Markdown-посилань і якорів.
- Нові шаблони та команди `./advent new shader`, `./advent new app`, `./advent new doc`, `./advent new spec`, `./advent new credits`, а також папка `docs/templates/`, реєстр `docs/design/README.md` і форма GitHub Issue для пропозицій ADR.
- Юніт-тести інструмента `./advent` у `tools/tests/test_advent.py` (запускаються в CI на Python 3.9).
- Опція CMake `ADVENT_REQUIRE_SHADERS`, прапор `./advent build -W`/`--warnings-as-errors`, режим `--branch` у `./advent lint`, прапори `--info`/`--headless` у `advent_sandbox` та файл `.clangd` для стабільної роботи `clangd`.

### Змінено

- Суворіші перевірки в CI та локально: `-Wundef` і `-Wextra-semi` у GCC/Clang, `clang-20` + `clang-tidy-20` на Linux у CI, компіляція шейдерів на Windows через `glslc`, зафіксований `cmakelang[YAML]==0.6.13`, перевірка відповідності тегу версії в `release.yml`, компактний архів `0.x` без несамодостатніх `lib/`/`include/` та повні тексти ліцензій (`Vulkan-Headers/LICENSES/*`, `fmt.license.rst`).
- Хук `pre-commit` тепер блокує коміт, якщо відсутні `clang-format` або `cmake-format`, а `commit-msg` перевіряє відсутність `Co-Authored-By:` на всіх комітах включно з merge-комітами.
- Додано `CMAKE_OSX_DEPLOYMENT_TARGET=14.0` для macOS, `CMAKE_MSVC_DEBUG_INFORMATION_FORMAT=Embedded` у `windows-debug`, `WIN32_LEAN_AND_MEAN`/`NOMINMAX` на Windows і робочу директорію для Xcode/VS.
- Синхронізовано документацію, правила для ШІ-агентів, `LICENSE` та `AUTHORS.md`.

### Виправлено

- `cmake/Shaders.cmake`: замінено пару генераторних виразів `$<$<CONFIG:Release>:-O> $<$<NOT:$<CONFIG:Release>>:-g>` на `$<IF:$<CONFIG:Release>,-O,-g>`, що усуває передавання порожнього аргументу `""` у `glslc` на всіх конфігураціях і генераторах.
- `advent::core::vulkanLoaderVersion()` тепер потокобезпечна і повертає `std::nullopt` при нульовій версії loader'а; у `apps/sandbox/src/Main.cpp` і шаблоні `AppMain.cpp` додано захист від `argc <= 0` і `nullptr` перед `subspan(1)`.
- `./advent changelog` тепер знаходить останній релізний тег на гілці `dev` (fallback на `git tag --list`), `./advent build` скидає закешований `ADVENT_WARNINGS_AS_ERRORS=ON`, `./advent shaders` переконфігуровує CMake після встановлення `glslc`, а `./advent doctor` коректно перевіряє версію MSVC (`cl`) і не падає через старий додатковий компілятор на Linux.
- `./advent lint`, `./advent format`, guards у `tools/advent/checks.py` (незастейджений розмір файлів, якорі `_` і дублікати заголовків, title у Markdown-посиланнях, папки для спеціальних імен ресурсів, ширший список заборонених заголовків) та `advent` (перевірка працездатності `python3` у Git Bash) стали надійнішими.
- `.github/workflows/release.yml`: надійний пошук Python на Windows, обов'язкова перевірка наявності всіх файлів ліцензій і POSIX-шляхи у `.zip`; розширено LFS-правила для `tests/data/` у `.gitattributes` та синхронізовано приклади в `docs/style/Cpp.md`, `docs/style/CMake.md` і `docs/Tooling.md`.
- `advent::core::vulkanLoaderVersion()` більше не викликає `volkFinalize()`, якщо `volk` уже ініціалізовано рендерером.
- `./advent ide xcode` тепер завжди перегенерує `.xcodeproj`, `./advent setup` використовує `git lfs install --local --skip-repo`, `./advent clean` прибирає битий симлінк `compile_commands.json`, а `./advent docs` точно парсить версію з `project(AdventEngine ...)`.
- Усунено конфлікт `OUTPUT_DIR` шейдерів у multi-config генераторах, додано перевірку версії CMake для `DEPFILE`, нормалізацію CRLF для `cmake-format` на Windows, захист `compile_commands.json` від перезапису GCC-пресетом та виправлено порядок приватних заголовків у `.clang-format`.
- Виправлено бите посилання в `.agents/external-skills/cpu-cache-opt/SKILL.md`.

## [0.1.0] — 2026-12-15

### Додано

- Правила проєкту: стиль коду (C++, CMake, GLSL, тести, ресурси), робота з Git, версіонування, журнал рішень.
- Конфігурації `clang-format`, `clang-tidy`, `cmake-format`, `.editorconfig`, `.gitattributes` з Git LFS.
- Git-хуки: форматування, перевірка повідомлень комітів, блокування великих файлів поза LFS.
- Командний рядок `./advent` для Linux, macOS і Windows: `setup`, `doctor`, `format`, `new class/module/adr`, `docs`, `clean`, `ide nvim`.
- Шаблони комітів, pull request-ів та issues.
- Налаштування Doxygen для HTML-документації з темою doxygen-awesome-css.
- Сторонні бібліотеки у `vendor/`: Vulkan-Headers і volk (Vulkan SDK 1.4.363), VulkanMemoryAllocator 3.5.0, GLFW 3.5.1, GLM 1.0.3, spdlog 1.17.0, doctest 2.5.3, stb_image 2.34.
- Каркас збірки CMake: пресети для Linux (GCC, Clang), macOS, Windows; суворі попередження; санітайзери; компіляція шейдерів.
- Бібліотека `Advent::Engine` з інформацією про версію і збірку, застосунок `sandbox`, юніт-тести.
- Команди `./advent build`, `run`, `test`, `lint`, `shaders`, `ide xcode` / `vs` / `nvim`.
- GitHub Actions: кросплатформний CI (Linux GCC/Clang/ASan + `clang-tidy`, macOS arm64/ASan, Windows MSVC, формат, Doxygen strict, Python 3.9 check, перевірка заголовка PR), автопублікація документації на GitHub Pages, авторелізи на тег `v*.*.*` зі зведеними ліцензіями та Dependabot.
- Автоматичне підхоплення `ccache`/`sccache` і швидкого лінкера (`mold`/`lld`), CMake-таргет `docs`, оновлення git-коміту під час збірки (`GitCommit.cpp`), збереження підпапок у компіляції шейдерів та ізоляція `Vulkan`/`volk`/`VMA` як `PRIVATE`-залежностей `Advent::Engine`.
- Середовище для ШІ-агентів ([ADR 0012](docs/decisions/0012-ai-agents-and-skills.md)): `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`, спільні скіли в `.agents/skills/` (із симлінком `.claude/skills`), ізольовані аудовані зовнішні скіли в `.agents/external-skills/`, файл `AUTHORS.md`, заборона `Co-Authored-By:` у хуку й CI, а також `docs/Roadmap.md`.
