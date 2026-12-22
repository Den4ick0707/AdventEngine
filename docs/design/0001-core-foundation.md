# 0001. Фундамент модуля `core` (Фаза 1, `v0.2.0`)

- **Статус:** Прийнято
- **Дата:** 2026-12-23
- **Автори:** Daniil Daryev
- **Пов'язані ADR:** [ADR 0002](../decisions/0002-cpp23.md), [ADR 0004](../decisions/0004-code-style.md), [ADR 0006](../decisions/0006-doctest.md), [ADR 0009](../decisions/0009-error-handling.md)

## Проблема і цілі

Перед переходом до `platform` (Фаза 2) та Vulkan-рендерера (Фаза 3) усі модулі рушія потребують
спільного, нуль-залежного фундаменту `advent::core`:

1. **Єдиний тип очікуваної помилки** `advent::core::Error` + утиліти для `std::expected<T, advent::core::Error>` без винятків.
2. **Контракт інваріантів** (`ADVENT_ASSERT`, `ADVENT_VERIFY`, `ADVENT_UNREACHABLE`) із нульовою вартістю у `Release` та можливістю тестування в `doctest`.
3. **Власна легка система логування** (`ADVENT_LOG_*`) на базі C++23 `<format>` без сторонніх бібліотек (`spdlog` повністю видалено).
4. **Базові утиліти та структури даних:** `Handle<Tag>` / `HandlePool<Tag, T>` (generation-based індекси), `Clock` / `Time`, типізована шина подій (`EventBus`), базові алокатори (`LinearAllocator`, `PoolAllocator`).
5. **100% CPU-only покриття юніт-тестами** (`doctest`, мітка `unit`) на Linux (GCC, Clang, ASan+UBSan), macOS і Windows (MSVC).

## Не-цілі

У Фазі 1 свідомо **не** робимо:
- Асинхронний фоновий потік логування, ротацію файлів на диску або JSON-логи (синхронних потокобезпечних sink-ів достатньо до появи профілювання).
- Багатопотоковий job system / work-stealing scheduler (буде окрема специфікація перед Фазою 4).
- Вікна, файлову систему, ввід або Vulkan-ініціалізацію (це Фази 2–3).
- Загальноцільові контейнери, що дублюють `std::vector` / `std::unordered_map` без виміряної потреби.

## Публічний API та межі модулів

Усі публічні типи належать модулю `advent::core` (`@ingroup Core`) і розміщуються в `engine/include/advent/core/`.
У публічних заголовках дозволено **лише стандартну бібліотеку C++23** (жодних `Vulkan`, `GLFW`, `VMA`, `stb`, `doctest` чи ОС-заголовків на кшталт `<windows.h>` / `<unistd.h>`).

### 1. `Error.hpp` — `advent::core::Error`

Канонічне ім'я — строго **`advent::core::Error`** (без дублюючого `using core::Error;` у кореневому `namespace advent`, щоб у кожному місці було явно видно походження типу).

```cpp
namespace advent::core {

enum class ErrorCode : std::uint16_t {
	Unknown = 0,
	InvalidArgument,
	OutOfRange,
	NotFound,
	AlreadyExists,
	InvalidState,
	IoFailure,
	ParseFailure,
	OutOfMemory,
	Unsupported,
	PlatformFailure,
	GraphicsFailure,
};

struct Error {
	ErrorCode code = ErrorCode::Unknown;
	std::string message;
	std::source_location location = std::source_location::current();
};

template<typename T>
using Result = std::expected<T, Error>;

[[nodiscard]] std::string_view errorCodeName(ErrorCode code) noexcept;
[[nodiscard]] Error makeError(
	ErrorCode code,
	std::string message,
	std::source_location location = std::source_location::current()
);

} // namespace advent::core
```

- Усі публічні функції, які можуть завершитися очікуваною помилкою, мають атрибут `[[nodiscard]]` і повертають `advent::core::Result<T>` (або `std::expected<T, advent::core::Error>`).
- `std::unexpected(makeError(...))` або хелпер `unexpectedError(...)` формує помилку з автоматичним захопленням `std::source_location`.
- Будь-який виняток зі STL (`<format>`, `std::bad_alloc` на межі) перехоплюється у `.cpp` і конвертується у `Error` або `ADVENT_LOG_CRITICAL`.

### 2. `Assert.hpp` — інваріанти й макроси

- `ADVENT_ENABLE_ASSERTS` вмикається за замовчуванням у `Debug` та `RelWithDebInfo` (через `engine/CMakeLists.txt` або `!defined(NDEBUG)` / явний `target_compile_definitions`) і вимикається в `Release` (`0` накладних витрат).
- Публічні макроси:
  - `ADVENT_ASSERT(expr)` і `ADVENT_ASSERT_MSG(expr, ...)` — перевірка інваріантів; активні лише коли `ADVENT_ENABLE_ASSERTS == 1`; аргумент `expr` не обчислюється в `Release`.
  - `ADVENT_VERIFY(expr)` і `ADVENT_VERIFY_MSG(expr, ...)` — завжди обчислює `expr` (і в `Release`), але зупиняє виконання при порушенні лише коли `ADVENT_ENABLE_ASSERTS == 1`.
  - `ADVENT_UNREACHABLE()` — сигналізує про недосяжну гілку (у Debug викликає `assertFailed`, у Release — `std::unreachable()`).
- **Тестованість у `doctest`:**
  - За замовчуванням збій інваріанта логує деталі (`expression`, `file`, `line`, `function`, `message`), викликає `debugBreak()` і `std::abort()`.
  - Підтримується заміна обробника через `setAssertHandler(AssertHandler handler)` (з RAII-обгорткою `ScopedAssertHandler` у тестах), щоб юніт-тести могли перевіряти спрацювання `ADVENT_ASSERT` без падіння процесу.
- **Конвенція макросів (`clang-tidy` та Doxygen):**
  - Затверджені функціональні макроси `ADVENT_*` позначаються точково `// NOLINT(cppcoreguidelines-macro-usage)` із коротким поясненням (чому макрос необхідний: ліниве обчислення, stringification `#expr`, видалення в Release).
  - Внутрішні допоміжні макроси `ADVENT_DETAIL_*` обов'язково загортаються у `/// @cond` ... `/// @endcond`, щоб не засмічувати Doxygen і не ламати `./advent docs --strict`.

### 3. `Log.hpp` — власна система логування на C++23 `<format>`

Власна реалізація без зовнішніх бібліотек (`spdlog` не використовується):

```cpp
namespace advent::core {

enum class LogLevel : std::uint8_t {
	Trace = 0,
	Debug,
	Info,
	Warn,
	Error,
	Critical,
	Off,
};

struct LogMessage {
	LogLevel level = LogLevel::Info;
	std::string_view category;
	std::string_view text;
	std::source_location location;
	std::uint64_t timestampUs = 0;
	std::uint64_t threadId = 0;
};

class ILogSink {
public:
	virtual ~ILogSink() = default;
	virtual void write(const LogMessage& message) = 0;
	virtual void flush() = 0;
};

} // namespace advent::core
```

- **Макроси:** `ADVENT_LOG_TRACE(...)`, `ADVENT_LOG_DEBUG(...)`, `ADVENT_LOG_INFO(...)`, `ADVENT_LOG_WARN(...)`, `ADVENT_LOG_ERROR(...)`, `ADVENT_LOG_CRITICAL(...)` (а також варіанти з категорією або компактна категорія за замовчуванням `"Engine"`).
- **Компіляційне вирізання:** `ADVENT_LOG_ACTIVE_LEVEL` дозволяє повністю вирізати `Trace`/`Debug` у `Release` без обчислення аргументів.
- **Форматування:** перевірка форматного рядка під час компіляції через `std::format_string<Args...>` та `std::format` (або `std::vformat` у `.cpp` для зменшення інстанціювання шаблонів у заголовках).
- **Стандартні sink-и:**
  - `ConsoleSink` — виводить у `stdout` (`Trace`..`Info`) / `stderr` (`Warn`..`Critical`) з опційними ANSI-кольорами (визначається через `isatty` / Windows VT console у `.cpp`).
  - Підключення кастомних `ILogSink` (зокрема для перехоплення логів у юніт-тестах).
- **Потокобезпека:** глобальний реєстр логера захищений `std::mutex`; рівень логування читається через `std::atomic<LogLevel>` (relaxed), щоб швидка перевірка відсікала повідомлення без блокування м'ютекса.

### 4. `Handle.hpp` та `HandlePool.hpp`

- `Handle<Tag>` — легковаговий `trivially_copyable` 64-бітний (або 32+32 біти: `index`, `generation`) типізований дескриптор, що унеможливлює переплутування різних типів ресурсів (`Handle<MeshTag>` ≠ `Handle<TextureTag>`) і виявляє звернення до видалених об'єктів (use-after-free через перевірку `generation`).
- `HandlePool<Tag, T>` — щільне сховище (`std::vector` слотів + freelist індексів), O(1) `emplace` / `get` / `erase` / `isValid`, стабільні `Handle` без інвалідації вказівників.

### 5. `Clock.hpp` — час і цикл кадру

- Монотонний таймер на `std::chrono::steady_clock` (ніколи не стрибає назад при зміні системного часу).
- `Clock` (або `FrameTimer`): `tick()` повертає `deltaSeconds` (з опційним clamp для захисту від пауз у відладнику), `elapsedSeconds()`, `frameCount()`.
- Хелпер для фіксованого кроку симуляції (`FixedTimestep`: накопичувач + `consumeStep()` + коефіцієнт інтерполяції `alpha`).

### 6. `EventBus.hpp` — типізована шина подій

- Підписка за типом події `subscribe<EventT>(callback)` повертає RAII-токен `ScopedSubscription` (автоматичне відписування при знищенні — захист від висячих посилань).
- Два режими доставки:
  - `publish(const EventT& event)` — негайна синхронна доставка;
  - `enqueue(EventT event)` + `dispatchQueued()` — відкладена доставка між фазами кадру (безпечно викликати під час обробки іншої події).
- Мінімальна складність (без глобального сінглтона — `EventBus` є звичайним екземпляром, яким володіє застосунок/рушій).

### 7. `LinearAllocator.hpp` та `PoolAllocator.hpp`

- `LinearAllocator` (bump/arena): O(1) виділення з вирівнюванням (`alignof(T)` / power-of-two), масове скидання `reset()` наприкінці кадру (frame scratch memory), `allocate<T>(...)` / `allocateBytes(size, alignment)`.
- `PoolAllocator`: фіксований розмір блоку, O(1) `allocate` / `deallocate` через інтразивний freelist, нульова зовнішня фрагментація.
- Обидва алокатори працюють поверх наданого буфера або внутрішнього `std::aligned_val_t` блоку, без винятків (`nullptr` або `Result` при переповненні) і з перевіркою вирівнювання через `ADVENT_ASSERT`.

## Володіння пам'яттю і потокобезпека

| Компонент | Володіння | Потокобезпека |
|---|---|---|
| `Error` | Значення (value type, move-friendly) | Потокобезпечний для читання (immutable після створення) |
| `Assert` handler | Глобальний атомарний вказівник / м'ютекс | Потокобезпечний виклик; зміна обробника — лише на старті або в однопотокових тестах |
| `Logger` | Глобальний екземпляр з `std::shared_ptr<ILogSink>` | Повністю потокобезпечний (`std::atomic` фільтр + `std::mutex` при записі у sink-и) |
| `HandlePool<Tag, T>` | Володіє об'єктами `T` за значенням (RAII) | Не потокобезпечний (власність одного потоку або зовнішня синхронізація) |
| `Clock` / `EventBus` / Allocators | Звичайні RAII-об'єкти без глобального стану | Однопотокові за замовчуванням (чітко задокументовано в `@warning`) |

## Кросплатформні обмеження

- **Linux (GCC 14+, Clang 18+):** `std::format`, `std::expected`, `std::source_location`, `std::unreachable` доступні штатно; debug-break через `__builtin_trap()` або `std::raise(SIGTRAP)` у `.cpp`.
- **macOS (Apple Silicon, Apple Clang 16+):** використовувати `<format>` (НЕ `<print>`, щоб уникнути проблем доступності на старіших SDK); debug-break через `__builtin_debugtrap()`.
- **Windows (MSVC 19.40+):** `/utf-8` уже увімкнено `PUBLIC` у `ProjectDefaults.cmake`; ANSI-кольори в `ConsoleSink` вмикаються через `ENABLE_VIRTUAL_TERMINAL_PROCESSING` у `.cpp` (без витоку `<windows.h>` у заголовки); debug-break через `__debugbreak()`.

## План тестування

Усі тести додаються до `advent_tests_unit` (`tests/core/`, мітка `unit`, CPU-only):
- `ErrorTests.cpp`: створення `Error`, `errorCodeName`, `Result<T>` успіх/помилка, `std::source_location`, monadic-ланцюжки (`and_then`, `transform`).
- `AssertTests.cpp`: перехоплення збою через `ScopedAssertHandler` для `ADVENT_ASSERT`, `ADVENT_VERIFY` (побічний ефект виконується завжди).
- `LogTests.cpp`: форматування `<format>`, фільтрація за рівнем, кастомний тестовий `ILogSink`, конкурентний запис із кількох `std::jthread` під ASan+UBSan.
- `HandlePoolTests.cpp`: виділення, доступ, видалення, інвалідація старого `Handle` після перевикористання слота (generation bump), ітерація.
- `ClockTests.cpp`: монотонність `tick()`, обмеження `maxDelta`, фіксований крок `FixedTimestep`.
- `EventBusTests.cpp`: `publish`, `enqueue` + `dispatchQueued`, автоматичне відписування `ScopedSubscription`, підписка/відписка під час доставки.
- `AllocatorTests.cpp`: вирівнювання (1, 8, 16, 64 байти), переповнення, `reset()` для `LinearAllocator`, цикл allocate/free/reuse для `PoolAllocator` під ASan+UBSan.
- Оновлення `apps/sandbox/src/Main.cpp`: демонстрація `ADVENT_LOG_INFO` + `BuildInfo`.

## Критерії готовності

- [ ] Усі заголовки в `engine/include/advent/core/` мають повні Doxygen-коментарі (`./advent docs --strict` без попереджень).
- [ ] Код збирається з `-DADVENT_WARNINGS_AS_ERRORS=ON` на Linux (GCC + Clang), macOS і Windows (MSVC).
- [ ] Пройдено `./advent check` (включно з `ASan+UBSan`, `clang-tidy --all --warnings-as-errors`, межами `engine/`).
- [ ] Усі тести в `tests/core/` проходять як `unit` без GPU.
- [ ] Створено огляд модуля `docs/design/module-core.md` та оновлено `docs/Roadmap.md` і `CHANGELOG.md`.
