# Журнал змін

Усі помітні зміни AdventEngine. Формат — [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/),
версії — [SemVer](https://semver.org/lang/uk/). Правила — [docs/Versioning.md](docs/Versioning.md).

## [Unreleased]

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
