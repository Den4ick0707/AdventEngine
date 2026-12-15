# Документація: як писати і як генерувати

Документація рушія складається з двох частин, які Doxygen збирає в один HTML-сайт:

| Частина | Де | Мова |
|---|---|---|
| Довідка по API: класи, функції, файли, модулі | Коментарі `///` у `engine/include/` | Англійська |
| Сторінки: правила, рішення, гайди | `.md` файли в `docs/` | Українська |

## Генерація HTML

Потрібні [Doxygen](https://www.doxygen.nl/) 1.10+ і Graphviz (`dot`) для діаграм.

```bash
./advent docs               # згенерувати (з версією та Version.hpp)
./advent docs --strict      # перевірити без попереджень (як у CI)
./advent docs --serve       # локальний сервер і відкрити в браузері
cmake --build --preset linux-debug --target docs   # через CMake
```

Результат — `build/docs/index.html`. На кожен push у `dev` або `main` документація автоматично публікується на GitHub Pages (`.github/workflows/docs.yml`).

На сайті є:
- **пошук** по класах, функціях і файлах;
- **Topics (модулі)** — класи, згруповані за модулями рушія;
- **Classes / Namespaces / Files** — повні списки;
- діаграми наслідування класів і графи `#include`;
- усі сторінки з `docs/`.

## Групування за модулями

Кожен модуль рушія — група Doxygen. Група оголошується **один раз** у файлі
`engine/include/advent/<модуль>/Module.hpp`:

```cpp
/// @defgroup Renderer Renderer
/// @brief Vulkan rendering: devices, swapchain, pipelines, resources.
```

Кожен публічний клас модуля позначається тегом `@ingroup`:

```cpp
/// @brief Logical Vulkan device and its queues.
/// @ingroup Renderer
class VulkanDevice { ... };
```

Список груп:

| Група | Модуль | Що входить |
|---|---|---|
| `Core` | `advent/core` | Логування, assert-и, базові типи, час, події |
| `Platform` | `advent/platform` | Вікно, ввід, файлова система |
| `Renderer` | `advent/renderer` | Усе, що стосується Vulkan |

Новий модуль = новий рядок у цій таблиці + `Module.hpp` з `@defgroup`.

## Що і як документувати

Правила коментарів — у [style/Cpp.md](style/Cpp.md#4-коментарі-та-документація).

Doxygen попереджає про незадокументовані публічні класи та функції; у CI запущено `./advent docs --strict`, тому попередження блокують злиття PR.

## Сторінки в `docs/`

- Кожен документ починається із заголовка `# Назва` — він стає назвою сторінки на сайті.
- Посилання між документами — звичайні відносні Markdown-посилання: `[Стиль C++](style/Cpp.md)`.
  Вони працюють і на GitHub, і на сайті Doxygen.
- Новий документ додаємо до змісту в [docs/README.md](README.md).
