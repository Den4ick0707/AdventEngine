# Документація: як писати і як генерувати

Документація рушія складається з двох частин, які Doxygen збирає в один HTML-сайт:

| Частина | Де | Мова |
|---|---|---|
| Довідник API: класи, функції, файли, модулі | Коментарі `///` у `engine/include/` | Англійська |
| Сторінки: правила, рішення, гайди | `.md` файли в `docs/` | Українська |

## Генерація HTML

Потрібні [Doxygen](https://www.doxygen.nl/) 1.10+ і Graphviz (`dot`) для діаграм.

```bash
./advent docs               # згенерувати (з версією та Version.hpp)
./advent docs --strict      # перевірити без попереджень (як у CI)
./advent docs --serve       # локальний сервер і відкрити в браузері
cmake --build --preset linux-debug --target docs   # через CMake
```

Результат — `build/docs/index.html`. На кожен push у `dev` документація автоматично публікується на GitHub Pages (`.github/workflows/docs.yml`).

На сайті є:
- **пошук** класів, функцій і файлів;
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

Актуальний список модулів, просторів імен і груп Doxygen ведеться в одному місці — у [Architecture.md](Architecture.md).
Новий модуль = новий рядок у таблиці [Architecture.md](Architecture.md) + `Module.hpp` з `@defgroup`.

## Що і як документувати

Правила коментарів — у [style/Cpp.md](style/Cpp.md) (розділ 4 «Коментарі та документація»).

Doxygen попереджає про незадокументовані публічні класи та функції; у CI запущено `./advent docs --strict`, тому попередження блокують злиття PR.

## Шаблони документації

Готові шаблони лежать у `docs/templates/` і створюються через `./advent new`:

- `./advent new doc "Назва"` — довідка чи гайд у `docs/<Name>.md` (`docs/templates/doc.md`);
- `./advent new spec "Назва"` — дизайн-специфікація підсистеми у `docs/design/NNNN-<slug>.md` (`docs/templates/spec.md`) із записом у [design/README.md](design/README.md);
- `./advent new adr "Назва"` — архітектурне рішення у `docs/decisions/NNNN-<slug>.md` (`docs/decisions/0000-template.md`);
- `./advent new credits <папка>` — файл ліцензій ресурсів `CREDITS.md` (`docs/templates/credits.md`);
- `docs/templates/module_overview.md` — шаблон огляду завершеного модуля рушія (розміщується в `docs/design/`).

## Сторінки в `docs/`

- Кожен документ починається із заголовка `# Назва` — він стає назвою сторінки на сайті.
- Посилання між документами — звичайні відносні Markdown-посилання **без** `#якорів`: `[Стиль C++](style/Cpp.md)`.
  Doxygen не переписує міжфайлові посилання з `#...` (вони дають 404 на GitHub Pages), тому `./advent check` забороняє їх у файлах з `INPUT`.
- Посилання на файли поза `INPUT` Doxygen (`AGENTS.md`, `AUTHORS.md`, `tools/...`, `.github/...`) пишемо в бектиках, щоб `./advent docs --strict` проходив без попереджень.
- Новий документ додаємо до змісту в [docs/README.md](README.md).
