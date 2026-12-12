# Командний рядок `./advent`

Один інструмент для щоденної роботи: налаштування, перевірки, форматування, генерація коду, документація,
а згодом — збірка, запуск і тести. Однаково працює на **Linux, macOS і Windows**.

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
| `new adr "<Назва>"` | Новий запис у журналі рішень з наступним номером | ✅ |
| `docs` / `build docs` | HTML-документація (`--open` — відкрити, `--serve` — локальний сервер) | ✅ |
| `clean` | Видалити збірку (`--all` — усю папку `build/`, `--docs` — документацію) | ✅ |
| `ide nvim` | Посилання на `compile_commands.json` у корені для clangd | ✅ після кроку CMake |
| `build` | Зібрати рушій | ⏳ крок CMake |
| `run` | Зібрати й запустити sandbox | ⏳ крок CMake |
| `test` | Запустити тести | ⏳ крок CMake |
| `lint` | clang-tidy на змінених файлах | ⏳ крок CMake |
| `shaders [--watch]` | Скомпілювати шейдери | ⏳ крок CMake |
| `ide xcode` / `ide vs` | Згенерувати проєкт Xcode / Visual Studio | ⏳ крок CMake |

## Збірка

```bash
./advent build                          # усе, debug, поточна ОС
./advent build -c release               # конфігурація: debug | release | relwithdebinfo
./advent build -t sandbox               # ціль: all | engine | sandbox | tests
./advent build --compiler=clang         # gcc | clang | msvc | appleclang (за замовчуванням — типовий для ОС)
./advent build docs --open              # документація
```

| Параметр | Значення | За замовчуванням |
|---|---|---|
| `-c`, `--config` | `debug`, `release`, `relwithdebinfo` (оптимізований код + символи для дебагера) | `debug` |
| `-t`, `--target` | `all`, `engine`, `sandbox`, `tests` | `all` |
| `-p`, `--platform` | `linux`, `macos`, `windows` | поточна ОС |
| `--compiler` | `gcc`, `clang`, `msvc`, `appleclang` | Linux — `gcc`, macOS — `appleclang`, Windows — `msvc` |

Обидві форми запису працюють: `--config=release` і `--config release`.

### Платформи

Зібрати програму під **іншу** ОС (крос-компіляція) з нашим стеком практично неможливо:
- **macOS** збирається лише на Mac (Apple SDK);
- **Windows** — лише на Windows (MSVC);
- **Linux** — на Linux, а з інших ОС — у Docker (з'явиться на кроці CMake).

Перевірка на всіх трьох ОС одночасно — у CI (з'явиться на кроці CI).

### Пресети і папки збірки

`./advent build` — лише зручна обгортка над **CMake Presets**. Логіки збірки в ньому немає: Xcode, CLion,
CI та `cmake --preset ...` збирають проєкт так само. Назва пресета = папка збірки `build/<пресет>`:

| Платформа + компілятор + конфігурація | Пресет |
|---|---|
| Linux, gcc, debug | `linux-debug` |
| Linux, clang, release | `linux-clang-release` |
| macOS, Apple Clang, debug | `macos-debug` |
| Windows, MSVC, relwithdebinfo | `windows-relwithdebinfo` |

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
./advent new adr "Система сутностей на ECS"     # docs/decisions/0010-systema-sutnostei-na-ecs.md
```

`new class` створює:

```
engine/include/advent/audio/SoundBank.hpp    ← клас у advent::audio, @ingroup Audio
engine/src/audio/SoundBank.cpp
tests/audio/SoundBankTests.cpp               ← TEST_SUITE "audio"
```

- Перевіряє назви (модуль — малими літерами, клас — PascalCase) і що модуль існує.
- Ніколи не перезаписує наявні файли.
- Створені файли одразу форматуються.
- Шаблони — у `tools/advent/templates/`; змінив шаблон → змінилися всі нові класи.

## Коди завершення

| Код | Значення |
|---|---|
| `0` | Успіх |
| `1` | Помилка (повідомлення — у виводі) або перевірка не пройшла (`format --check`, `doctor`) |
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
├── presets.py            ← назви пресетів і папок збірки
├── formatting.py         ← clang-format / cmake-format (спільне для format і хуків)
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
