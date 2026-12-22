# Еталонні шаблони коду C++, GLSL і CMake (`docs/templates/cpp/`)

У AdventEngine C++-файли, модулі, шейдери та застосунки створюються **вручну** (без генератора коду в `./advent new`).
Ця папка містить готові еталонні зразки, які на 100% відповідають `.clang-format`, `.clang-tidy`, `docs/Doxyfile` (`./advent docs --strict`) і правилам [Стиль C++](../../style/Cpp.md).

## Що тут є

| Файл | Для чого | Куди копіювати |
|---|---|---|
| `Module.hpp` | Новий модуль рушія (`@defgroup`) | `engine/include/advent/<module>/Module.hpp` (+ рядок у `docs/Architecture.md`) |
| `PublicClass.hpp`, `PublicClass.cpp` | Публічний клас із володінням ресурсом (RAII, Doxygen, `[[nodiscard]]`, `m_`) | `engine/include/advent/<module>/<Class>.hpp`, `engine/src/<module>/<Class>.cpp` |
| `PrivateClass.hpp`, `PrivateClass.cpp` | Приватний клас реалізації (бекенди Vulkan/GLFW/VMA/stb живуть лише тут) | `engine/src/<module>/<Class>.hpp`, `engine/src/<module>/<Class>.cpp` |
| `StructAndEnum.hpp` | Прості структури даних (без `m_`), `enum class` із Doxygen на кожному значенні, `using`, `constexpr k*` | `engine/include/advent/<module>/<Name>.hpp` |
| `HeaderOnlyTemplate.hpp` | Шаблонний / inline-заголовок із внутрішнім простором `detail` | `engine/include/advent/<module>/<Name>.hpp` (і `.inl` за потреби) |
| `UnitTest.cpp` | Юніт-тести `doctest` (`unit` та `gpu` сьюти) | `tests/<module>/<Class>Tests.cpp` |
| `Shader.vert`, `Shader.frag`, `Shader.comp` | GLSL 460 шейдери з явними `layout(...)` | `engine_resource/shaders/<name>.{vert,frag,comp}` |
| `AppCMakeLists.txt`, `AppMain.cpp` | Міні-застосунок у `apps/<name>/` | `apps/<name>/CMakeLists.txt`, `apps/<name>/src/Main.cpp`, `apps/<name>/assets/.gitkeep` |

## Чекліст після створення файлів вручну

1. Нові `.cpp` додай явно до `engine/CMakeLists.txt`, нові `*Tests.cpp` — до `tests/CMakeLists.txt` (жодного `file(GLOB)` для C++).
2. Новий застосунок у `apps/<name>/` підключи в кореневому `CMakeLists.txt` під `if(ADVENT_BUILD_APPS)`.
3. Новий модуль додай у таблицю модулів у `docs/Architecture.md`.
4. Перевір усе перед комітом: `./advent check`.
