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

## Шаблони документації

Готові шаблони лежать у `docs/templates/` і створюються через `./advent new`:

- `./advent new doc "Назва"` — довідка чи гайд у `docs/<Name>.md` (`docs/templates/doc.md`);
- `./advent new spec "Назва"` — дизайн-специфікація підсистеми у `docs/design/NNNN-<slug>.md` (`docs/templates/spec.md`) із записом у [design/README.md](design/README.md);
- `./advent new adr "Назва"` — архітектурне рішення у `docs/decisions/NNNN-<slug>.md` (`docs/decisions/0000-template.md`);
- `./advent new credits <папка>` — файл ліцензій ресурсів `CREDITS.md` (`docs/templates/credits.md`);
- `docs/templates/module_overview.md` — шаблон огляду завершеного модуля рушія.

## Сторінки в `docs/`

- Кожен документ починається із заголовка `# Назва` — він стає назвою сторінки на сайті.
- Посилання між документами — звичайні відносні Markdown-посилання: `[Стиль C++](style/Cpp.md)`.
  Вони працюють і на GitHub, і на сайті Doxygen.
- Посилання на файли поза `INPUT` Doxygen (`AGENTS.md`, `AUTHORS.md`, `tools/...`, `.github/...`) пишемо в бектиках, щоб `./advent docs --strict` проходив без попереджень.
- Новий документ додаємо до змісту в [docs/README.md](README.md).
