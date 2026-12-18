# Командний рядок `./advent`

Один інструмент для щоденної роботи: налаштування, перевірки, форматування, генерація коду, документація,
збірка, запуск, тести й статичний аналіз. Однаково працює на **Linux, macOS і Windows**.

```bash
./advent <команда> [параметри]      # Linux, macOS, Git Bash
.\advent <команда> [параметри]      # Windows: PowerShell, cmd
```

`./advent --help` — список команд, `./advent <команда> --help` — параметри і приклади.

Рішення про інструмент — [ADR 0010](decisions/0010-cli-in-python.md).

## Команди

| Команда | Що робить | Стан |
|---|---|---|
| `setup` | Налаштувати щойно склонований репозиторій: git-хуки, шаблон коміту, Git LFS, перевірка інструментів | ✅ |
| `doctor` | Повна діагностика: інструменти та версії, налаштування git, Vulkan і GPU, команди встановлення | ✅ |
| `format` | Відформатувати C++ і CMake (`--check` — лише перевірити, `--changed` — лише змінені файли) | ✅ |
| `new module <назва>` | Новий модуль рушія: `Module.hpp` з групою Doxygen | ✅ |
| `new class <модуль>/<Клас>` | Новий клас: `.hpp`, `.cpp` і файл тестів за правилами стилю | ✅ |
| `new shader <назва> [--compute]` | Новий GLSL 460 шейдер: `.vert`+`.frag` або `.comp` у `engine_resource/shaders/` | ✅ |
| `new app <назва>` | Новий міні-застосунок у `apps/<назва>/` (CMake, `Main.cpp`, `assets/.gitkeep`) | ✅ |
| `new adr "<Назва>" [--slug]` | Новий запис у журналі рішень (`docs/decisions/`) з наступним номером | ✅ |
| `new spec "<Назва>" [--slug]` | Нова дизайн-специфікація підсистеми (`docs/design/`) з наступним номером | ✅ |
| `new doc "<Назва>" [--slug]` | Нова сторінка документації (`docs/*.md`) за шаблоном | ✅ |
| `new credits <папка>` | Файл ліцензій ресурсів `CREDITS.md` у вказаній папці | ✅ |
| `docs` / `build docs` | HTML-документація (`--open`, `--serve`, `--port 8000`, `--strict` — попередження як помилки) | ✅ |
| `clean` | Видалити збірку (`--all` — усю папку `build/`, `--docs` — документацію) | ✅ |
| `build` | Зібрати рушій (`-c`, `-t`, `-W`/`--warnings-as-errors`, `--compiler`, `--sanitize`, `--fresh`) | ✅ |
| `run [app] [-- аргументи]` | Зібрати й запустити застосунок з `apps/` (`sandbox` за замовчуванням) | ✅ |
| `test` | Тести (`--filter "*назва*"`, `--gpu`) | ✅ |
| `lint` | clang-tidy: змінені файли, `--branch [dev]`, `--all`, `--fix`, `-W`/`--warnings-as-errors` | ✅ |
| `check` | Повний перед-PR gate (`--quick`, `--guards-only`, `--no-build`, `--no-sanitize`, `--no-lint`, `--no-docs`) | ✅ |
| `changelog` | Згенерувати чернетку `CHANGELOG.md` із Conventional Commits (`--since`, `--all`, `--write`) | ✅ |
| `shaders [--watch]` | Скомпілювати шейдери; з `--watch` — при кожній зміні | ✅ |
| `ide nvim` | Посилання на `compile_commands.json` у корені для clangd | ✅ |
| `ide xcode` / `ide vs` | Згенерувати й відкрити проєкт Xcode (macOS) / Visual Studio (Windows), з `--no-open` — без відкриття | ✅ |

## Збірка

```bash
./advent build                          # усе, debug, поточна ОС
./advent build -c release               # конфігурація: debug | release | relwithdebinfo
./advent build -t sandbox               # ціль: all | engine | sandbox | tests | shaders
./advent build --compiler=clang         # gcc | clang | msvc | appleclang (за замовчуванням — типовий для ОС)
./advent build --sanitize               # debug з AddressSanitizer + UBSan (Linux, macOS)
./advent build -W                       # попередження як помилки (як у CI)
./advent build --fresh                  # переконфігурувати CMake з нуля
./advent build docs --open              # документація
```

| Параметр | Значення | За замовчуванням |
|---|---|---|
| `-c`, `--config` | `debug`, `release`, `relwithdebinfo` (оптимізований код + символи для дебагера) | `debug` |
| `-t`, `--target` | `all`, `engine`, `sandbox`, `tests`, `shaders` | `all` |
| `-W`, `--warnings-as-errors` | увімкнути `-DADVENT_WARNINGS_AS_ERRORS=ON` (у `build` без `-W` скидається на `OFF`; `test`/`run`/`shaders` зберігають поточне значення з кешу) | вимкнено |
| `--compiler` | `gcc`, `clang` (Linux); `appleclang` (macOS); `msvc` (Windows) | типовий для ОС |
| `--sanitize` | ASan + UBSan, пресет `<ОС>-asan` або `<ОС>-<компілятор>-asan` (напр., `linux-clang-asan`) | вимкнено |
| `--fresh` | переконфігурувати CMake з нуля | — |

Ті самі `-c`, `--compiler`, `--sanitize`, `--fresh` приймають `run`, `test`, `lint`, `shaders`, `ide`, `check` (`clean` приймає `-c`, `--compiler`, `--sanitize`, `--docs`, `--all` — без `--fresh`).

Обидві форми запису працюють: `--config=release` і `--config release`.

### Платформи

`./advent build` завжди збирає під **поточну** ОС — кожен учасник збирає нативно на своїй машині.
Крос-компіляції немає: macOS збирається лише на Mac, Windows — лише на Windows. Перевірку на всіх трьох
ОС і релізні збірки робить CI (`.github/workflows/ci.yml`, `release.yml`). Деталі — [Building.md](Building.md).

### Пресети і папки збірки

`./advent build` — лише зручна обгортка над **CMake Presets** (`CMakePresets.json`). Логіки збірки в ньому
немає: Xcode, CLion, CI та `cmake --preset ...` збирають проєкт так само. Назва пресета = папка збірки
`build/<пресет>`. Повний список — [Building.md](Building.md) (розділ «Пресети»):

| Платформа + компілятор + конфігурація | Пресет |
|---|---|
| Linux, gcc, debug | `linux-debug` |
| Linux, clang, release | `linux-clang-release` |
| macOS, Apple Clang, debug | `macos-debug` |
| Windows, MSVC, relwithdebinfo | `windows-relwithdebinfo` |
| Linux, ASan + UBSan | `linux-asan` |

`./advent run -- <аргументи>`: усе після `--` передається програмі без змін.

## Загальні параметри

Працюють з будь-якою командою, до або після її назви:

| Параметр | Що робить |
|---|---|
| `--dry-run` | Лише показати, що буде зроблено (які файли створено / видалено, які команди запущено), нічого не змінюючи |
| `-v`, `--verbose` | Показувати кожну команду, яку запускає `./advent` |
| `--no-color` | Вивід без кольорів (також вимикається змінною `NO_COLOR` або коли вивід не в термінал) |

## Генерація коду: `new`

```bash
./advent new module audio
./advent new class audio/SoundBank              # .hpp + .cpp + тест
./advent new class core/Handle --header-only    # без .cpp
./advent new class core/Uuid --no-test          # без тесту
./advent new shader mesh                        # mesh.vert + mesh.frag
./advent new shader post/bloom_blur --compute   # bloom_blur.comp
./advent new app demo_lights                    # новий застосунок у apps/
./advent new adr "Система сутностей на ECS"     # docs/decisions/0013-systema-sutnostei-na-ecs.md
./advent new spec "Модуль ядра core"            # docs/design/0001-modul-iadra-core.md
./advent new doc "Робота з шейдерами"           # docs/RobotaZSheideramy.md
./advent new credits engine_resource/textures   # CREDITS.md у папці ресурсів
```

`new class` створює:

```
engine/include/advent/audio/SoundBank.hpp    ← клас у advent::audio, @ingroup Audio
engine/src/audio/SoundBank.cpp
tests/audio/SoundBankTests.cpp               ← TEST_SUITE_BEGIN("audio"); ... TEST_SUITE_END();
```

- Перевіряє назви (модуль — малими літерами, клас — PascalCase) і що модуль існує.
- Ніколи не перезаписує наявні файли.
- Створені файли одразу форматуються.
- Шаблони коду — у `tools/advent/templates/`, шаблони документів — у `docs/templates/` (і `docs/decisions/0000-template.md`).

## Коди завершення

| Код | Значення |
|---|---|
| `0` | Успіх |
| `1` | Помилка (повідомлення — у виводі), код повернення зовнішньої команди або перевірка не пройшла (`format --check`, `doctor`, `check`) |
| `2` | Неправильні аргументи |
| `127` | Не знайдено Python |
| `130` | Перервано (Ctrl+C) |

## Як влаштовано і як додати команду

```
advent                    ← запуск на Linux / macOS / Git Bash (sh)
advent.cmd                ← запуск на Windows (PowerShell, cmd)
tools/advent/
├── __main__.py           ← перевірка версії Python, запуск cli.main
├── cli.py                ← розбір аргументів, список команд
├── ui.py                 ← кольоровий вивід, повідомлення
├── proc.py               ← пошук і запуск інструментів, --dry-run
├── host.py               ← визначення ОС, підказки встановлення
├── presets.py            ← вибір пресета, configure / build, середовище MSVC, compile_commands.json
├── formatting.py         ← clang-format / cmake-format (спільне для format і хуків)
├── checks.py             ← guards: LFS-вказівники, заборонені вихідники, snake_case, межі API, Markdown
├── commands/             ← одна команда = один файл
└── templates/            ← шаблони для new
```

Нова команда:
1. Файл `tools/advent/commands/<назва>.py` з функціями `run(args)` і `register(subparsers, common)`
   (приклад — `clean.py`).
2. Додати модуль у список у `cli.py` → `build_parser()`.
3. Рядок у таблицю команд цього документа.

Правила для коду інструмента:
- **Лише стандартна бібліотека Python, сумісність з Python 3.9** (macOS постачає 3.9 разом з Xcode).
- Шляхи — через `pathlib`, запуск програм — лише через `proc.run` / `proc.capture` (тоді працюють
  `--dry-run` і `--verbose`).
- Повідомлення для людей — українською, через `ui.ok/warn/error/hint`; помилки — `raise ui.AdventError(...)`.
- Код, специфічний для ОС, — через `host.current_platform()`.
