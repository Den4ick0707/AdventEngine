# 0005. HTML-документація через Doxygen

- **Статус:** Прийнято
- **Дата:** 2026-12-12 *(оновлено: 2026-12-23)*

## Контекст

Потрібна єдина HTML-документація, яка об'єднує довідник публічного C++ API (класи, модулі, діаграми, пошук)
і проєктні сторінки з `docs/`.

## Розглянуті варіанти

1. **Doxygen** — напряму парсить C++23, будує групи модулів і діаграми Graphviz, підтримує Markdown-сторінки.
2. **Sphinx + Breathe** — гнучкий, але потребує Python-стек і reStructuredText.
3. **MkDocs Material** — зручний для Markdown, але слабкий для C++ API.

## Рішення

**Doxygen (1.9.8+)** + тема **doxygen-awesome-css** (у `vendor/doxygen-awesome-css/`) + Graphviz (`dot`).
Конфігурація — `docs/Doxyfile`, CMake-інтеграція — `cmake/Docs.cmake`, команда — `./advent docs`.

## Наслідки

- Публічні API в `engine/include/advent/` документуються коментарями `///` з `@brief`, `@param`, `@return`, `@ingroup`
  (включно зі значеннями `enum class`: `WARN_IF_UNDOC_ENUM_VAL = YES`; див. [Documentation.md](../Documentation.md)).
- `./advent docs --strict` і CI трактують будь-яке попередження Doxygen як помилку.
- Гілка `dev` автоматично публікує актуальну HTML-документацію на GitHub Pages через `.github/workflows/docs.yml`.
