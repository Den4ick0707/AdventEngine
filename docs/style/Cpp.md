# Стиль коду: C++

Правила для всього коду рушія: `engine/`, `apps/`, `tests/`. На `vendor/` вони не поширюються.

> **Джерело правди** — файли `.clang-format` (форматування) і `.clang-tidy` (назви та статичний аналіз)
> у корені репозиторію. Цей документ пояснює їх людською мовою. Якщо вони розходяться — правий конфіг,
> а документ треба виправити.

## 1. Назви

| Що | Правило | Приклад |
|---|---|---|
| Класи, структури | `PascalCase` | `VulkanDevice` |
| Інтерфейси (абстрактні класи без даних) | `I` + `PascalCase` | `IRenderer` |
| `enum class` та його значення | `PascalCase` | `KeyCode::Escape` |
| Псевдоніми типів (`using`) | `PascalCase` | `using EntityId = std::uint32_t;` |
| Шаблонні параметри, концепти | `PascalCase` | `template<typename T, typename Allocator>` |
| Функції, методи | `camelCase` | `createSwapchain()` |
| Локальні змінні, параметри | `camelCase` | `imageIndex` |
| Приватні та захищені поля класу | `m_` + `camelCase` | `m_device` |
| Статичні поля класу | `s_` + `camelCase` | `s_instanceCount` |
| Глобальні змінні | `g_` + `camelCase` | `g_engineConfig` |
| Константи (`constexpr`, константи простору імен, `static const`) | `k` + `PascalCase` | `kMaxFramesInFlight` |
| Простори імен | малими літерами | `advent::renderer` |
| Макроси | `ADVENT_` + `UPPER_CASE` | `ADVENT_ASSERT(x)` |

### Уточнення

- **Прості структури даних** (усі поля публічні, без логіки) — **без** `m_`:
  ```cpp
  struct Vertex {
  	glm::vec3 position;
  	glm::vec2 uv;
  };
  ```
- **Геттери — без `get`**: `handle()`, `width()`, `isRunning()`. Сеттери — з `set`: `setTitle()`.
- **Булеві** функції та змінні читаються як питання: `isVisible`, `hasDepth`, `canPresent()`.
- **Локальна `const`-змінна** — звичайний `camelCase` (`const auto extent = ...;`). Префікс `k` — лише для
  справжніх констант: `constexpr`, констант рівня простору імен/класу та `static const` (`.clang-tidy`).
- **Абревіатури** пишемо як слово: `GpuBuffer`, `loadPng()`, `m_vkInstance` (а не `GPUBuffer`, `loadPNG()`).
  Виняток — типи з Vulkan/сторонніх бібліотек, їх не перейменовуємо.

## 2. Файли

| Правило | Приклад |
|---|---|
| Назва файлу = назва головного класу в ньому | `RenderTarget.hpp`, `RenderTarget.cpp` |
| Заголовки — `.hpp`, реалізація — `.cpp`, inline-шаблони — `.inl` | |
| Захист від повторного включення — `#pragma once` | |
| Публічні заголовки рушія — `engine/include/advent/<модуль>/` | `advent/renderer/RenderTarget.hpp` |
| Приватні заголовки — поруч із `.cpp` у `engine/src/<модуль>/` | `engine/src/renderer/VulkanDevice.hpp` |
| Простір імен = модуль | `advent::renderer`, `advent::core` |

Нові модулі, класи, структури, `enum class` і тести створюємо **вручну** за еталонними шаблонами у `docs/templates/cpp/`.

### Порядок `#include`

clang-format сортує й групує їх автоматично. Групи, розділені порожнім рядком:

```cpp
#include "advent/renderer/RenderTarget.hpp" // 0. own header of this .cpp

#include "advent/core/Log.hpp"              // 1. public engine headers

#include "renderer/VulkanDevice.hpp"        // 2. private engine headers (engine/src/)

#include <volk.h>                           // 3. volk / vulkan (must precede GLFW & VMA)

#include <GLFW/glfw3.h>                     // 4. other vendor/ libraries

#include <cstdint>                          // 5. standard library
#include <vector>

#include <unistd.h>                         // 6. system/platform headers
```

Публічні заголовки рушія завжди підключаємо **повним шляхом** від `advent/`, у лапках (у `engine/include/advent/` лапкові `#include` без префікса `advent/` блокуються `./advent check`). Приватні заголовки всередині `engine/src/` підключаються відносно `engine/src/` (наприклад, `"core/GitCommit.hpp"`).

## 3. Форматування

| Правило | Значення |
|---|---|
| Відступ | 1 таб (ширина відображення — 4) |
| Вирівнювання | Таби для відступу, пробіли для вирівнювання — код рівний за будь-якої ширини табу |
| Довжина рядка | 120 символів |
| Фігурні дужки | На тому ж рядку — для всього: класів, функцій, `if`, `for`, лямбд |
| `if` / `for` / `while` | **Завжди** з `{}`, навіть для одного виразу (clang-format додає їх сам) |
| Вказівники й посилання | Біля типу: `int* ptr`, `const Device& device` |
| `public:` / `private:` | На рівні `class`, без відступу |
| Простори імен | Вміст без відступу; закривна дужка з коментарем `// namespace advent` |

Повний приклад:

```cpp
#pragma once

#include <cstdint>

namespace advent::renderer {

constexpr std::uint32_t kMaxFramesInFlight = 2;

/// @brief Tracks dimensions and lifecycle state of a render target.
/// @ingroup Renderer
class RenderTarget {
public:
	/// @brief Creates a render target with the given pixel dimensions.
	/// @param width Width in pixels.
	/// @param height Height in pixels.
	explicit RenderTarget(std::uint32_t width, std::uint32_t height);

	/// @brief Releases GPU-side render target resources.
	~RenderTarget();

	RenderTarget(const RenderTarget&) = delete;
	RenderTarget& operator=(const RenderTarget&) = delete;
	RenderTarget(RenderTarget&&) = delete;
	RenderTarget& operator=(RenderTarget&&) = delete;

	/// @brief Target width in pixels.
	[[nodiscard]] std::uint32_t width() const { return m_width; }

	/// @brief Resizes the target to new pixel dimensions.
	/// @note Recreates GPU-side attachments on the next frame.
	void resize(std::uint32_t width, std::uint32_t height);

private:
	std::uint32_t m_width = 0;  ///< Current width in pixels.
	std::uint32_t m_height = 0; ///< Current height in pixels.

	static std::uint32_t s_targetCount;
};

} // namespace advent::renderer
```

## 4. Коментарі та документація

- **Мова коментарів у коді — англійська.** Документи в `docs/` — українською.
- `///` — документаційний коментар (потрапляє в HTML-документацію Doxygen).
- `///<` — опис поля в тому ж рядку.
- `//` — звичайний коментар для читача коду (в документацію не потрапляє).
- `/* */` — не використовуємо (окрім тимчасового закоментування).

**Обов'язково документуємо:** публічні класи, структури, `enum`, публічні методи та вільні функції в
`engine/include/`. **Не обов'язково:** приватні члени, код у `.cpp`, тести.

Теги Doxygen, які використовуємо:

| Тег | Навіщо |
|---|---|
| `@brief` | Коротко, одним реченням — що робить |
| `@param name` | Опис параметра |
| `@return` | Що повертає |
| `@note` | Важливе зауваження |
| `@warning` | Небезпека: потоки, час життя, продуктивність |
| `@ingroup Module` | До якого модуля належить клас (Core, Platform, Renderer, …) |
| `@see` | Посилання на пов'язаний клас чи функцію |

Коментар пояснює **чому**, а не **що**: `// Wait for the previous frame to avoid overwriting its uniform buffer`,
а не `// wait for fence`.

`TODO` пишемо з іменем автора: `// TODO(name): handle swapchain recreation on resize`.

Детальніше про генерацію HTML — у [Documentation.md](../Documentation.md).

## 5. Мова C++

Стандарт — **C++23** (див. [ADR 0002](../decisions/0002-cpp23.md)). Код має збиратися на GCC, Clang, MSVC
та Apple Clang.

- **`auto`** — коли тип очевидний із правої частини або занадто довгий (ітератори, лямбди). Не для
  простих чисел: `std::uint32_t count = 0;`, а не `auto count = 0u;`.
- **Власність:** `std::unique_ptr` за замовчуванням, `std::shared_ptr` — лише коли власність справді спільна.
  Сирий вказівник `T*` означає «не володію, може бути null»; посилання `T&` — «не володію, не null».
- **Обробка помилок:** для очікуваних помилок (файл не знайдено, шейдер не скомпілювався) —
  `std::expected<T, advent::core::Error>`. Винятки — не використовуємо в коді рушія. Порушення інваріантів — `ADVENT_ASSERT`. Див. [ADR 0009](../decisions/0009-error-handling.md) та [0001-core-foundation.md](../design/0001-core-foundation.md).
- **RAII** для всіх ресурсів (Vulkan-об'єкти, файли, пам'ять). Класи, що володіють ресурсом, —
  некопійовані; переміщення — за потреби.
- **`[[nodiscard]]`** — на функціях, результат яких не можна ігнорувати (геттери, `create*`, `expected`).
- **`enum class`** замість звичайного `enum`.
- **`std::span`** для передачі масивів замість пари «вказівник + розмір».
- **Не використовувати:** `using namespace` у заголовках; `#define` для констант (є `constexpr`);
  C-приведення `(int)x` (є `static_cast`); `new`/`delete` напряму.
- **Фічі C++23 з неповною підтримкою** (наприклад `std::print` на Apple Clang) — перед використанням
  перевірити, що CI зелений на всіх трьох платформах.

## 6. Інструменти

| Інструмент | Що робить | Як запустити |
|---|---|---|
| clang-format | Форматування | `./advent format` (або автоматично в IDE та `pre-commit`) |
| clang-tidy | Назви, баги, сучасний C++ | `./advent lint` (або автоматично в IDE через clangd) |
| `.editorconfig` | Таби, кінці рядків, кодування для будь-якого редактора | Автоматично в IDE |

У CI та `./advent check` попередження `clang-tidy` уже є помилками (`--warnings-as-errors`).

Якщо правило clang-tidy заважає в конкретному місці — вимикаємо **точково і з поясненням**:

```cpp
// NOLINTNEXTLINE(cppcoreguidelines-pro-type-member-init): filled by vkGetPhysicalDeviceProperties
VkPhysicalDeviceProperties properties;
```
