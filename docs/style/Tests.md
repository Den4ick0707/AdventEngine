# Стиль коду: тести

Фреймворк — [doctest](https://github.com/doctest/doctest) (див. [ADR 0006](../decisions/0006-doctest.md)).
Тести запускаються через CTest.

## 1. Файли

Структура `tests/` повторює `engine/src/`:

```
engine/src/core/Log.cpp              →  tests/core/LogTests.cpp
engine/src/renderer/ShaderCache.cpp  →  tests/renderer/ShaderCacheTests.cpp
```

| Правило | Приклад |
|---|---|
| Один файл тестів на клас / файл рушія | `LogTests.cpp` |
| Назва — `<Клас>Tests.cpp` | `Vec3Tests.cpp` |
| Набір тестів = модуль | `TEST_SUITE_BEGIN("core");` … `TEST_SUITE_END();` |

## 2. Назви тестів

`TEST_CASE` — повне речення англійською: **що** перевіряється і **який очікується результат**.
`SUBCASE` — варіанти одного сценарію.

```cpp
#include "advent/core/HandlePool.hpp"
#include "advent/core/Math.hpp"

#include <doctest/doctest.h>

TEST_SUITE_BEGIN("core");

TEST_CASE("normalize returns a vector of unit length") {
	const auto result = advent::core::normalize(advent::core::Vec3{3.0F, 4.0F, 0.0F});
	CHECK(advent::core::length(result) == doctest::Approx(1.0F));
}

TEST_CASE("Handle pool reuses freed slots") {
	advent::core::HandlePool pool;
	const auto first = pool.allocate();

	SUBCASE("after release") {
		pool.release(first);
		CHECK(pool.allocate().index == first.index);
	}
	SUBCASE("but bumps the generation") {
		pool.release(first);
		CHECK(pool.allocate().generation != first.generation);
	}
}

TEST_SUITE_END();
```

`TEST_SUITE_BEGIN` / `TEST_SUITE_END` замість `TEST_SUITE("core") { ... }`: clang-format не розуміє макрос
із фігурними дужками і зсуває весь вміст. Еталонний шаблон файлу тестів — `docs/templates/cpp/UnitTest.cpp`.

## 3. Правила

- **Юніт-тести — швидкі і детерміновані**: без вікна, GPU, мережі, таймерів, випадковості без
  фіксованого seed. Увесь набір має проходити за секунди.
- Тести, яким потрібен GPU, драйвер Vulkan або вікно, розміщуються в сьюті з `gpu` у назві (наприклад, `TEST_SUITE_BEGIN("core.gpu");`), запускаються через CTest із міткою `gpu` (`./advent test --gpu`) і в CI пропускаються.
- `REQUIRE` — коли без цієї умови тест не має сенсу продовжувати; інакше — `CHECK`.
- Числа з плаваючою комою — лише через `doctest::Approx`.
- Тестові дані (файли) — у `tests/data/`, шлях — через визначення `ADVENT_TEST_DATA_DIR` з CMake.
- Знайдений баг → спершу тест, що його відтворює, потім виправлення.
- Імена в тестах — за правилами [Cpp.md](Cpp.md); документаційні коментарі `///` не потрібні.
