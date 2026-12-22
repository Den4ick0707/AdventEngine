# Сторонні бібліотеки (`vendor/`)

Реєстр усіх бібліотек, що зберігаються в репозиторії як вихідний код ([ADR 0001](../docs/decisions/0001-vendor-sources.md)).
**Цей файл — джерело правди про версії та наші правки.** Як користуватися бібліотеками в коді рушія —
[docs/Libraries.md](../docs/Libraries.md).

## Бібліотеки

| Бібліотека | Версія | Спосіб | Джерело | Ліцензія | Для чого |
|---|---|---|---|---|---|
| `Vulkan-Headers` | `vulkan-sdk-1.4.363.0` | subtree | [KhronosGroup/Vulkan-Headers](https://github.com/KhronosGroup/Vulkan-Headers) | Apache-2.0 або MIT | Оголошення Vulkan API |
| `volk` | `vulkan-sdk-1.4.363.0` | subtree | [zeux/volk](https://github.com/zeux/volk) | MIT | Завантаження Vulkan під час виконання |
| `VulkanMemoryAllocator` | `v3.5.0` | subtree | [GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator](https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator) | MIT | Виділення пам'яті GPU |
| `glfw` | `3.5.1` | subtree | [glfw/glfw](https://github.com/glfw/glfw) | zlib (+ Wayland MIT на Linux, SDL_GameControllerDB zlib) | Вікна і ввід |
| `glm` | `1.0.3` | subtree | [g-truc/glm](https://github.com/g-truc/glm) | MIT або Happy Bunny | Математика |
| `doxygen-awesome-css` | `v2.5.0` | subtree | [jothepro/doxygen-awesome-css](https://github.com/jothepro/doxygen-awesome-css) | MIT | Тема HTML-документації (лише документація) |
| `doctest` | `v2.5.3` | один заголовок | [doctest/doctest](https://github.com/doctest/doctest) | MIT | Юніт-тести |
| `stb` | `stb_image` v2.34 (коміт `21866938`) | один заголовок | [nothings/stb](https://github.com/nothings/stb) | MIT або public domain | Завантаження зображень |

Vulkan-Headers і volk — **з одного тегу Vulkan SDK**: оновлювати їх тільки разом.

## Наші правки (`ADVENT PATCH`)

Кожна правка в коді бібліотеки позначена коментарем `ADVENT PATCH:` — знайти всі: `grep -rn "ADVENT PATCH" vendor/`.

| Бібліотека | Файл | Що змінено і чому |
|---|---|---|
| Vulkan-Headers | `.gitattributes` | Upstream задає `* text=auto` і `*.cpp`/`*.h text`, перекриваючи кореневе `vendor/** -text -eol` (на Windows із `core.autocrlf=true` файли переписувалися б у CRLF). Замінено на `* -text -eol` зі збереженням upstream Apache-2.0 заголовка |

## Відомі upstream-файли, які ігноруються нашим інструментарієм

Оскільки бібліотеки зберігаються цілком ([ADR 0001](../docs/decisions/0001-vendor-sources.md)), у `vendor/` присутні upstream-файли, що **не** впливають на правила рушія:
- `vendor/VulkanMemoryAllocator/AGENTS.md` — документація VMA для ШІ (внесена в allowlist у `tools/advent/checks.py`; ніколи не перекриває кореневий `AGENTS.md`).
- `vendor/VulkanMemoryAllocator/bin/VmaSample_Release_vs2026.exe` — upstream-приклад VMA (не використовується у збірці).
- `vendor/glfw/.editorconfig`, `vendor/VulkanMemoryAllocator/src/.editorconfig`, `vendor/VulkanMemoryAllocator/.clang-tidy` — upstream-конфіги (ігноруються `./advent format` і `./advent lint`).

## Як додати бібліотеку

```bash
git subtree add --squash --prefix=vendor/<назва> <url репозиторію> <тег>
```

1. `--squash` — у наш репозиторій потрапляє лише код потрібної версії, без усієї історії бібліотеки.
2. Перевірити новий subtree на upstream `.gitattributes` (що перекривають `vendor/** -text -eol`) та файли інструкцій ШІ (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`) — `./advent check --guards-only` перевіряє обидва ризики автоматично.
3. Під'єднати в `cmake/Dependencies.cmake`: `add_subdirectory(... EXCLUDE_FROM_ALL SYSTEM)`, вимкнути приклади, тести і встановлення бібліотеки.
4. Оновити таблицю вище, `THIRD_PARTY_LICENSES.md`, [docs/Libraries.md](../docs/Libraries.md) та (якщо бібліотека потрапляє в бінарники) список `third_party` в `.github/workflows/release.yml`.
5. Single-header бібліотеки (як doctest, stb) — просто копія заголовка і файлу ліцензії в `vendor/<назва>/`.

## Як оновити бібліотеку

```bash
git subtree pull --squash --prefix=vendor/<назва> <url репозиторію> <новий тег>
```

Наші правки `ADVENT PATCH` зливаються з новою версією, як звичайний merge; конфлікт — лише якщо
upstream змінив ті самі рядки. Після оновлення: зібрати, запустити `./advent check --fresh`, оновити версію в таблиці.

Коміти змін у `vendor/` — **окремо** від нашого коду, з типом `vendor(<назва>)` ([GitWorkflow.md](../docs/GitWorkflow.md)).
PR із `git subtree` зливаються **лише через Create a merge commit** (ніколи Squash!).

## Чому бібліотеки зберігаються цілком

Документацію, приклади і тести бібліотек **не видаляємо**: тоді `git subtree pull` оновлює їх без конфліктів.
У збірку потрапляє лише те, що ми під'єднали в CMake.

Файли в `vendor/` зберігаються **байт у байт як в upstream** — без перетворення кінців рядків
(`.gitattributes`: `vendor/** -text -eol linguist-vendored`), інакше оновлення конфліктували б.
