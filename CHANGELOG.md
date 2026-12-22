# Журнал змін

Усі помітні зміни AdventEngine. Формат — [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/),
версії — [SemVer](https://semver.org/lang/uk/). Правила — [docs/Versioning.md](docs/Versioning.md).

## [Unreleased]

### Додано

- Команда `./advent check` (повний перед-PR gate і режим `--guards-only` для CI) та `./advent changelog` для генерації чернеток `CHANGELOG.md` із Conventional Commits.
- Модуль `tools/advent/checks.py` із жорсткими перевірками репозиторію: ліміт розміру файлів ≤ 5 МБ (поза `vendor/`), блокування вихідних файлів (`.blend`, `.psd`, `.kra`, `.spp`), контроль `snake_case` у папках ресурсів (включно з `tests/data/`), заборона `throw` та приватних/відносних заголовків у `engine/include/`, перевірка битих Markdown-посилань, якорів, міжфайлових Doxygen-якорів і SSOT/governance.
- Нові шаблони документів (`docs/templates/`), команди `./advent new doc`, `./advent new spec`, `./advent new credits`, еталонні шаблони коду для ручного створення (`docs/templates/cpp/`), реєстр `docs/design/README.md`, перша специфікація `docs/design/0001-core-foundation.md` та форма GitHub Issue для пропозицій ADR.
- Нові проєктні скіли C++23 та CS (`.agents/skills/advent-cpp23-patterns`, `advent-data-structures`, `advent-math-geometry`), SSOT-матриця в `docs/README.md` і автоматичні перевірки governance/SSOT, ізоляції `vendor/`-комітів та AI-атрибуції в описах PR.
- Реальний smoke-шейдер (`engine_resource/shaders/fullscreen.vert` + `common/fullscreen.glsl`), розділення тестів на CTest-набори `unit` (CPU-only) і `gpu`, опція CMake `ADVENT_BUILD_APPS` та CI smoke-тест зовнішнього `add_subdirectory()`.
- Юніт-тести інструмента `./advent` у `tools/tests/test_advent.py` (33 тести, запускаються в CI на Linux, macOS і Windows).
- Опція CMake `ADVENT_REQUIRE_SHADERS`, прапор `./advent build -W`/`--warnings-as-errors`, режим `--branch` у `./advent lint`, прапори `--info`/`--headless` у `advent_sandbox` та файл `.clangd` для стабільної роботи `clangd`.

### Змінено

- Суворіші перевірки в CI та локально: `-Wundef` і `-Wextra-semi` у GCC/Clang, `clang-20` + `clang-tidy-20` на Linux у CI, компіляція шейдерів на Windows через `glslc`, зафіксований `cmakelang[YAML]==0.6.13`, перевірка відповідності тегу версії в `release.yml`, компактний архів `0.x` без несамодостатніх `lib/`/`include/` та повні тексти ліцензій (`Vulkan-Headers/LICENSES/*`, `fmt.license.rst`).
- Хук `pre-commit` тепер блокує коміт, якщо відсутні `clang-format` або `cmake-format`, а `commit-msg` перевіряє відсутність `Co-Authored-By:` на всіх комітах включно з merge-комітами.
- Додано `CMAKE_OSX_DEPLOYMENT_TARGET=14.0` для macOS, `CMAKE_MSVC_DEBUG_INFORMATION_FORMAT=Embedded` у `windows-debug`, `WIN32_LEAN_AND_MEAN`/`NOMINMAX` на Windows і робочу директорію для Xcode/VS.
- Синхронізовано документацію, правила для ШІ-агентів, `LICENSE` та `AUTHORS.md`; консолідовано журнал рішень (`docs/decisions/0001`–`0011`, об'єднано повне вендорування в ADR 0001, зафіксовано канонічний тип `advent::core::Error` у ADR 0009 і специфікації `0001-core-foundation.md`).
- Відмова від **Git LFS** ([ADR 0007](docs/decisions/0007-asset-storage.md)): видалено 4 LFS-хуки та правила LFS у `.gitattributes`, запроваджено безкоштовну дворівневу стратегію ресурсів (≤ 5 МБ у Git, важкі пакети поза Git).
- Видалено `vendor/spdlog/` (логування Фази 1 будуватиметься як власний модуль на C++23 `<format>`), прибрано CLI-кодогенерацію C++/GLSL і `./advent build docs` (замінено на ручне створення за `docs/templates/cpp/` та `./advent docs`), очищено дублікати зовнішніх скілів.

### Виправлено

- CMake і кросплатформність: `Docs.cmake` (`Doxygen_dot_FOUND`/`Doxygen::dot` для Graphviz і out-of-source ізоляція), `Dependencies.cmake` (захист від колізій `doctest`/`stb` при `add_subdirectory()`), `ProjectDefaults.cmake` і `CompilerWarnings.cmake` (коректні прапорці MSVC vs `clang-cl`, `PUBLIC /utf-8`, `/opt/homebrew/lib` `BUILD_RPATH` на Apple Silicon), `CMakePresets.json` (виправлено `Embedded` PDB лише для `Debug`/`RelWithDebInfo`, `x64`/`host=x64`, `/usr/bin/clang` для macOS Ninja, пресети `macos-xcode-debug` і `windows-vs-debug`) та `Shaders.cmake` (`-g` у `RelWithDebInfo`, `COMMAND_EXPAND_LISTS`, `*.glsl` fallback `DEPENDS`).
- Ліцензії та `vendor/`: відновлено upstream Apache-2.0 заголовок у `vendor/Vulkan-Headers/.gitattributes`, додано 9 Wayland MIT та `SDL_GameControllerDB` zlib ліцензій у `release.yml`, виправлено детермінований `.tar.gz` (`gzip mtime=0`) і перевірку анотованих тегів.
- CLI, хуки й CI: `pre-commit` тепер інспектує застейджені блоби `engine/` (`git show :path`), `write_utf8_lf()` захищає від CRLF на Windows, `lint.py` додає `--extra-arg=-Wno-unknown-warning-option` для GCC-пресетів, `check.py` використовує `ast.parse` без створення `.pyc` і пропускає `clang-tidy` на Windows MSVC, `tools/setup_github.py` примусово задає `merge`-only на `Protect main` і захист тегів `Protect release tags`.

- `cmake/Shaders.cmake`: замінено пару генераторних виразів `$<$<CONFIG:Release>:-O> $<$<NOT:$<CONFIG:Release>>:-g>` на `$<IF:$<CONFIG:Release>,-O,-g>`, що усуває передавання порожнього аргументу `""` у `glslc` на всіх конфігураціях і генераторах.
- `advent::core::vulkanLoaderVersion()` тепер потокобезпечна і повертає `std::nullopt` при нульовій версії loader'а; у `apps/sandbox/src/Main.cpp` і шаблоні `AppMain.cpp` додано захист від `argc <= 0` і `nullptr` перед `subspan(1)`.
- `./advent changelog` тепер знаходить останній релізний тег на гілці `dev` (fallback на `git tag --list`), `./advent build` скидає закешований `ADVENT_WARNINGS_AS_ERRORS=ON`, `./advent shaders` переконфігуровує CMake після встановлення `glslc`, а `./advent doctor` коректно перевіряє версію MSVC (`cl`) і не падає через старий додатковий компілятор на Linux.
- `./advent lint`, `./advent format`, guards у `tools/advent/checks.py` (незастейджений розмір файлів, якорі `_` і дублікати заголовків, title у Markdown-посиланнях, папки для спеціальних імен ресурсів, ширший список заборонених заголовків) та `advent` (перевірка працездатності `python3` у Git Bash) стали надійнішими.
- `.github/workflows/release.yml`: надійний пошук Python на Windows, обов'язкова перевірка наявності всіх файлів ліцензій і POSIX-шляхи у `.zip`; розширено LFS-правила для `tests/data/` у `.gitattributes` та синхронізовано приклади в `docs/style/Cpp.md`, `docs/style/CMake.md` і `docs/Tooling.md`.
- `advent::core::vulkanLoaderVersion()` більше не викликає `volkFinalize()`, якщо `volk` уже ініціалізовано рендерером.
- `./advent ide xcode` тепер завжди перегенерує `.xcodeproj`, `./advent setup` використовує `git lfs install --local --skip-repo`, `./advent clean` прибирає битий симлінк `compile_commands.json`, а `./advent docs` точно парсить версію з `project(AdventEngine ...)`.
- Усунено конфлікт `OUTPUT_DIR` шейдерів у multi-config генераторах, додано перевірку версії CMake для `DEPFILE`, нормалізацію CRLF для `cmake-format` на Windows, захист `compile_commands.json` від перезапису GCC-пресетом та виправлено порядок приватних заголовків у `.clang-format`.
- Виправлено бите посилання в `.agents/external-skills/cpu-cache-opt/SKILL.md`.
- `.clang-format`: винесено `<volk.h>`/`<vulkan/*>` вище за `<GLFW/glfw3.h>` та `<vk_mem_alloc.h>` (збереження `glfwCreateWindowSurface`), додано `IncludeIsMainRegex: '(Tests?)?$'`; `.clang-tidy` отримав Windows-сумісний `HeaderFilterRegex` та `ExcludeHeaderFilterRegex` для `vendor/`; `.editorconfig` тепер коректно обробляє `.clangd` (YAML) і не чіпає `vendor/**`.
- `advent_engine` отримав `GLFW_INCLUDE_NONE`; виправлено `vulkanLoaderVersion()` (одноразова проба без циклу `dlopen`/`dlclose`), додано внутрішній заголовок `engine/src/core/GitCommit.hpp`, ініціалізацію за замовчуванням і `operator==` у `Version`, перевірку `argv != nullptr`, `VERBATIM` для `advent_git_commit`, валідацію `Shaders.cmake` (без `HINTS /bin /Bin` і з `-O` у `RelWithDebInfo`), `CMAKE_CONFIGURE_DEPENDS` і очистку `build/docs` у `Docs.cmake`, `PUBLIC` link-options у `Sanitizers.cmake`, ізольований `block(SCOPE_FOR VARIABLES)` у `Dependencies.cmake`, мінімальні версії компіляторів у `ProjectDefaults.cmake` та `Embedded` PDB для `windows-relwithdebinfo` і явний генератор VS 2022 у `CMakePresets.json`.
- `vendor/Vulkan-Headers/.gitattributes`: додано `ADVENT PATCH` (`* -text -eol`) для збереження файлів байт-у-байт на Windows.
- `./advent`: усунено подвійну реконфігурацію/перезбірку `-W`→`OFF` у `check`/`test`/`run`/`shaders`, виправлено `advent.cmd` (Windows Store stub), `advent` (перевірка Python 3.9+, `CDPATH`), `capture_text` (не змішує `stderr` зі структурованим `stdout`), `checks.py` (цифрові роздільники `1'000`, `.mm`, `tests/data/`, нетрекані файли, 0-байт LFS, GitHub-якорі з `--`, міжфайлові Doxygen-якорі), `hook.py` (`git commit -v` scissors, `Reapply "`, AI-футери, перевірка меж `engine/` у `pre-commit`), `new.py` (`_pascal_slug` для PascalCase, `\` на Windows, атомарний запис, екранування `|`), `lint.py` (невалідний `--branch`, `fatal error:`, `-W`), `doctor.py`, `setup_github.py` (UTF-8 на Windows), `changelog.py`, `docs.py`, `shaders.py`, `clean.py`, `ide.py`, `setup.py`, `format.py`, `cli.py` (`--` лише для `run`, `--no-color --help` на Python 3.14) та розширено `tools/tests/test_advent.py` до 23 тестів (із drift-перевірками CI і міток).
- CI/CD і шаблони: винесено `pr-title.yml` (редагування опису PR не перезапускає 4 ОС), зафіксовано всі GitHub Actions за повними SHA, додано `timeout-minutes`, звужено права `release.yml`/`docs.yml`, публікація GitHub Pages лише з `dev`, додано `validate`-job (SemVer, `main`, CMake, `CHANGELOG`), `SHA256SUMS.txt` і детерміновані `.tar.gz`, додано Clang Release і Release smoke-тести, виправлено `render: cpp` у `feature_request.yml`, `dependabot.yml`, `.gitignore`, `.gitattributes`, `.gitmessage`.
- Видалено невикористане навчальне фото `engine_resource/textures/test_photo_albedo.jpg`.
- Виправлено 5 битих Doxygen-посилань із `#якорем` і бейдж `LICENSE` у `README.md`, прибрано сирі посилання в `vendor/README.md`, узгоджено hotfix-політику, модулі `core`/`platform`, `docs/design/`, інструкції `docs/` і `CHANGELOG.md`, посилено `.claude/settings.json` (`$schema`, `permissions.deny`), `AGENTS.md` і скіли.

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
- Середовище для ШІ-агентів ([ADR 0011](docs/decisions/0011-ai-agents-and-skills.md)): `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json`, спільні скіли в `.agents/skills/` (із симлінком `.claude/skills`), ізольовані аудовані зовнішні скіли в `.agents/external-skills/`, файл `AUTHORS.md`, заборона `Co-Authored-By:` у хуку й CI, а також `docs/Roadmap.md`.

[Unreleased]: https://github.com/Den4ick0707/AdventEngine/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Den4ick0707/AdventEngine/releases/tag/v0.1.0
