# Документація AdventEngine

Тут зібрано правила команди, рішення та довідник рушія.
Ці сторінки також входять до HTML-документації, яку генерує Doxygen (разом зі списком класів і файлів).

**Новий учасник?** Почни з [Tooling.md](Tooling.md) (налаштування) → [style/](style/README.md) → [GitWorkflow.md](GitWorkflow.md).

## Правила команди

| Документ | Про що |
|---|---|
| [style/](style/README.md) | Стиль коду і файлів: [C++](style/Cpp.md), [CMake](style/CMake.md), [шейдери](style/Shaders.md), [тести](style/Tests.md), [ресурси](style/Assets.md) |
| [GitWorkflow.md](GitWorkflow.md) | Гілки, коміти, pull request-и, issues, шаблони |
| [Versioning.md](Versioning.md) | SemVer, CHANGELOG, як випустити реліз |
| [Tooling.md](Tooling.md) | Встановлення інструментів, git-хуки, Neovim і Xcode |
| [Cli.md](Cli.md) | Команда `./advent`: setup, doctor, format, new, docs, build… |
| [Documentation.md](Documentation.md) | Як писати документацію і як згенерувати HTML-сайт |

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
| [design/README.md](design/README.md) | Дизайн-специфікації підсистем (RFC / API / кросплатформні обмеження) |

Готові шаблони документів (`doc.md`, `spec.md`, `credits.md`, `module_overview.md` для `docs/design/`) лежать у `docs/templates/`.

## Правило «одного джерела»

Кожен факт описується **в одному місці**, інші документи на нього посилаються.

- Правила форматування: джерело правди — `.clang-format`, `.clang-tidy`, `.cmake-format.yaml`; `style/` їх пояснює.
- Версія рушія — `project(VERSION ...)` у `CMakeLists.txt`; історія змін — `CHANGELOG.md`.
- Версії бібліотек і наші правки в них — `vendor/README.md`.
- Причини рішень — `decisions/`.
