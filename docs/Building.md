# Збірка

Кожен учасник збирає рушій **на своїй ОС, нативно**: Linux — на Linux, macOS — на Mac, Windows — на Windows.
Збірку на всіх трьох ОС одночасно і релізні версії робить CI на GitHub
([ADR 0003](decisions/0003-target-platforms.md)).

Інструменти і їх встановлення — [Tooling.md](Tooling.md).

## Мінімальні версії компіляторів (C++23)

Зафіксовано відповідно до [ADR 0002](decisions/0002-cpp23.md):

| Платформа | Компілятор | Мінімальна версія |
|---|---|---|
| Linux | GCC | 14+ |
| Linux | Clang | 18+ |
| macOS | Apple Clang (Xcode / CLT) | Xcode 16+ |
| Windows | MSVC (Visual Studio 2022) | 17.10+ |
| Усі ОС | CMake | 3.25+ |

## Швидкий старт

```bash
./advent setup      # один раз після клонування
./advent build      # зібрати (debug)
./advent run        # зібрати й запустити sandbox
./advent test       # тести
```

На Windows — те саме через `.\advent`. Усі команди — [Cli.md](Cli.md).

## Пресети

Уся конфігурація збірки — у `CMakePresets.json`. `./advent`, IDE і CI збирають через ті самі пресети,
тож результат однаковий. Папка збірки — `build/<пресет>/`.

| Пресет | ОС | Компілятор | Конфігурація | `./advent build …` |
|---|---|---|---|---|
| `linux-debug` | Linux | GCC | Debug | (за замовчуванням) |
| `linux-release` / `linux-relwithdebinfo` | Linux | GCC | Release / RelWithDebInfo | `-c release` / `-c relwithdebinfo` |
| `linux-clang-debug` (і `-release`, `-relwithdebinfo`) | Linux | Clang | … | `--compiler=clang` |
| `linux-asan` | Linux | GCC | Debug + ASan + UBSan | `--sanitize` |
| `linux-clang-asan` | Linux | Clang | Debug + ASan + UBSan | `--compiler=clang --sanitize` |
| `macos-debug` (і `-release`, `-relwithdebinfo`) | macOS | Apple Clang | … | (за замовчуванням) |
| `macos-asan` | macOS | Apple Clang | Debug + ASan + UBSan | `--sanitize` |
| `macos-xcode` | macOS | Apple Clang | проєкт Xcode | `./advent ide xcode` |
| `windows-debug` (і `-release`, `-relwithdebinfo`) | Windows | MSVC | … | (за замовчуванням) |
| `windows-vs` | Windows | MSVC | рішення Visual Studio | `./advent ide vs` |

`relwithdebinfo` — оптимізований код із символами для дебагера: для профілювання і багів, що
проявляються лише в Release.

### Без `./advent`

```bash
cmake --preset linux-debug
cmake --build --preset linux-debug
ctest --preset linux-debug
cmake --list-presets              # пресети, доступні на цій ОС
```

## Що збирається

| Ціль CMake | `./advent build -t …` | Що це | Результат |
|---|---|---|---|
| `advent_engine` (`Advent::Engine`) | `engine` | Бібліотека рушія | `build/<пресет>/lib/` |
| `advent_sandbox` | `sandbox` | Застосунок для експериментів | `build/<пресет>/bin/advent_sandbox` |
| `advent_tests` | `tests` | Юніт-тести (doctest) | `build/<пресет>/bin/advent_tests` |
| `advent_shaders` | `shaders` | GLSL → SPIR-V з `engine_resource/shaders/` | `build/<пресет>/shaders/<відносний-шлях>.spv` (для Xcode/VS: `shaders/<Config>/...`) |
| `docs` | — (`./advent docs`) | HTML-документація Doxygen | `build/docs/index.html` |

Згенеровані файли (наприклад, `advent/core/Version.hpp` з версією з `CMakeLists.txt`) — у
`build/<пресет>/generated/`, у git не потрапляють.

## Опції CMake

| Опція | За замовчуванням | Що робить |
|---|---|---|
| `ADVENT_BUILD_APPS` | `ON` (top-level) | Збирати приклади в `apps/` |
| `ADVENT_BUILD_SANDBOX` | `ON` (top-level) | Збирати sandbox (разом із `ADVENT_BUILD_APPS`) |
| `ADVENT_BUILD_TESTS` | `ON` (top-level) | Збирати тести |
| `ADVENT_COMPILE_SHADERS` | `ON` | Компілювати шейдери (потрібен `glslc`; якщо його немає — попередження, без помилки) |
| `ADVENT_REQUIRE_SHADERS` | `OFF` | Завершити конфігурацію помилкою, якщо `glslc` не знайдено (увімкнено в `ci.yml` і `release.yml`, не в локальних `*-release` пресетах) |
| `ADVENT_WARNINGS_AS_ERRORS` | `OFF` | Попередження в коді рушія — помилки (увімкнено в CI та `./advent build -W`) |
| `ADVENT_USE_CCACHE` | `ON` (top-level) | Автоматично підключати `ccache` / `sccache`, якщо встановлено |
| `ADVENT_USE_FAST_LINKER` | `ON` (top-level) | Автоматично використовувати `mold` або `lld` на Linux, якщо доступно |
| `ADVENT_SANITIZERS` | порожньо | `address;undefined` — санітайзери (пресети `*-asan`) |

Передати опцію: `cmake --preset linux-debug -DADVENT_WARNINGS_AS_ERRORS=ON`.

Попередження компілятора (`cmake/CompilerWarnings.cmake`) суворі: `-Wall -Wextra -Wpedantic -Wconversion
-Wshadow …` для GCC/Clang, `/W4 /permissive-` для MSVC. Вони діють лише на наш код — `vendor/` збирається
зі своїми налаштуваннями.

## Особливості ОС

### Linux
GLFW збирається з підтримкою і Wayland, і X11 — потрібні їхні заголовки:
- **Arch:** уже є в системі разом із `wayland` і `libx11`;
- **Ubuntu / Debian:** `sudo apt install libwayland-dev libxkbcommon-dev xorg-dev wayland-protocols`. (Завдяки `GLFW_INCLUDE_NONE` системні заголовки OpenGL `libgl-dev` не потрібні.)

### macOS
- Компілятор — Apple Clang з Xcode або Command Line Tools (`xcode-select --install`).
- Для пресетів macOS зафіксовано `CMAKE_OSX_DEPLOYMENT_TARGET=14.0` (під повну підтримку C++23 `std::expected`).
- Для **запуску** Vulkan потрібен Vulkan loader і MoltenVK: `brew install vulkan-loader molten-vk` (або LunarG Vulkan SDK; на Apple Silicon CMake додає `/opt/homebrew/lib` у `BUILD_RPATH` виконуваних файлів). Для збірки — не потрібен.
- Розробка в Xcode: `./advent ide xcode` генерує і відкриває `build/macos-xcode/AdventEngine.xcodeproj`.
- Релізи для macOS — лише **arm64** (Apple Silicon).

### Windows
- Компілятор — Visual Studio 2022+ з «Desktop development with C++».
- `.\advent build` сам знаходить Visual Studio і завантажує її середовище (`vcvars64`), окремий
  «Developer PowerShell» не потрібен.
- Розробка у Visual Studio: `.\advent ide vs`.

## Vulkan без Vulkan SDK

Для **збірки** Vulkan SDK не потрібен ні на одній ОС: заголовки — з `vendor/Vulkan-Headers`, а функції
Vulkan завантажує `volk` під час запуску. Для **запуску** потрібен драйвер GPU з Vulkan (на macOS — MoltenVK).
Перевірити: `./advent doctor` або `./advent run` (sandbox пише версію Vulkan-завантажувача).

## Якщо щось пішло не так

| Проблема | Рішення |
|---|---|
| Дивні помилки після оновлення CMake-файлів або компілятора | `./advent build --fresh` |
| Хочеться почати з чистого аркуша | `./advent clean --all` |
| Не знайдено інструмент | `./advent doctor` — покаже, чого бракує і як встановити |
| clangd у Neovim не бачить заголовків | `./advent ide nvim` |
