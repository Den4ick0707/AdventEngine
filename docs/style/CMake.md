# Стиль коду: CMake

> **Джерело правди для форматування** — `.cmake-format.yaml` (інструмент [cmakelang](https://cmake-format.readthedocs.io/)).
> Встановлення — у [Tooling.md](../Tooling.md).

## 1. Форматування

| Правило | Значення |
|---|---|
| Відступ | 1 таб, як у C++ |
| Довжина рядка | 120 |
| Команди | малими літерами: `add_library`, `target_link_libraries` |
| Ключові слова | ВЕЛИКИМИ: `PUBLIC`, `PRIVATE`, `STATIC`, `VERSION` |
| Довгий список аргументів | по одному на рядок, закривна дужка на окремому рядку |
| `if` / `endif` | без пробілу перед дужкою, `endif()` — без повтору умови |

```cmake
add_library(
	advent_engine STATIC
	src/core/Log.cpp
	src/platform/Window.cpp
	src/renderer/VulkanDevice.cpp
)
add_library(Advent::Engine ALIAS advent_engine)

target_link_libraries(advent_engine PUBLIC glm::glm PRIVATE volk::volk)

if(ADVENT_BUILD_TESTS)
	add_subdirectory(tests)
endif()
```

## 2. Назви

| Що | Правило | Приклад |
|---|---|---|
| Цілі | `advent_` + `snake_case` (виняток: top-level ціль `docs`) | `advent_engine`, `advent_sandbox`, `advent_tests` |
| Аліаси цілей (для підключення) | `Advent::` + `PascalCase` | `Advent::Engine` |
| Опції (`option`) і кеш-змінні | `ADVENT_` + `UPPER_CASE` | `ADVENT_BUILD_TESTS`, `ADVENT_SANITIZERS` |
| Власні функції та макроси | `advent_` + `snake_case` | `advent_add_shaders()` |
| Локальні змінні у функціях | `_` + `snake_case` | `_shader_output_dir` |
| Файли модулів | `PascalCase.cmake` | `cmake/CompilerWarnings.cmake` |

Підключати бібліотеки рушія — **лише через аліас**: `target_link_libraries(game PRIVATE Advent::Engine)`.
Якщо аліаса не існує, CMake одразу видасть помилку, а не тихо шукатиме системну бібліотеку.

## 3. Правила

- **Лише «target-based» CMake.** Усе налаштовується на цілі:
  `target_include_directories`, `target_compile_definitions`, `target_compile_options`, `target_link_libraries`.
  **Не використовувати** глобальні `include_directories()`, `add_definitions()`, `link_libraries()`,
  `set(CMAKE_CXX_FLAGS ...)`.
- **`PUBLIC` / `PRIVATE` / `INTERFACE` — завжди явно.** `PUBLIC` — лише якщо це потрібно тим, хто підключає
  ціль (наприклад, заголовки GLM використовуються в публічних заголовках рушія).
- **Список вихідних файлів C++ — явно**, без `file(GLOB ...)`. Так CMake гарантовано помічає новий файл,
  а в diff видно, що файл додано. Для автосортування списку можна поставити `# cmake-format: sortable`.
  (Єдиний виняток — `file(GLOB_RECURSE ... CONFIGURE_DEPENDS)` для GLSL-шейдерів у кореневому `CMakeLists.txt`.)
- **Кожна папка з кодом має свій `CMakeLists.txt`**; корінь лише підключає їх через `add_subdirectory`.
- **Повторювана логіка — у функції в `cmake/`**, а не копіюванням.
- **Сторонні бібліотеки** — `add_subdirectory(vendor/<lib> EXCLUDE_FROM_ALL SYSTEM)`
  (див. [ADR 0001](../decisions/0001-vendor-sources.md)).
- **Налаштування під компілятор / платформу** — через генераторні вирази або `if()` у модулях `cmake/`,
  не розкидані по всіх `CMakeLists.txt`.
- **Мінімальна версія CMake** — у кореневому `cmake_minimum_required`, більше ніде.
