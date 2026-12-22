<!--
Заголовок PR — у форматі Conventional Commits, англійською: він стане повідомленням squash-коміту.
  feat(renderer): add swapchain recreation on window resize
Правила: docs/GitWorkflow.md

Стратегія злиття:
  - Звичайні PR у dev → Squash and merge
  - PR зі змінами vendor/ (git subtree) або dev → main → Create a merge commit (НЕ Squash!)
-->

## Що змінено

<!-- Коротко: що робить цей PR. -->

## Чому

<!-- Яку проблему вирішує або що дає. Посилання на issue: Closes #… -->

## Тип зміни

- [ ] `feat` — нова можливість
- [ ] `fix` — виправлення бага
- [ ] `refactor` / `perf` — без зміни поведінки / оптимізація
- [ ] `vendor` — додавання, оновлення чи правка бібліотеки в `vendor/`
- [ ] `build` / `ci` / `docs` / `test` / `chore`
- [ ] ⚠️ Ламає публічний API рушія (BREAKING CHANGE — обов'язково додай `!` у заголовок PR для Squash-злиття)

## Як перевірено

<!-- Що запускав, на якій ОС/GPU. Для рендеру — скріншот «до / після». -->

- [ ] Linux
- [ ] Windows
- [ ] macOS

## Чекліст

- [ ] Пройдено `./advent check` (формат, guards/SSOT, тести CLI, збірка `-W`, юніт-тести, ASan/UBSan, `clang-tidy`, Doxygen strict)
- [ ] Жодних `Co-Authored-By:` або AI-атрибуції в комітах чи описі цього PR
- [ ] Публічні типи, методи та значення `enum class` задокументовані (`///`, англійською)
- [ ] Нові тести для нової логіки (якщо доречно)
- [ ] `CHANGELOG.md` → `[Unreleased]` оновлено (для `feat`, `fix`, `perf`, ламання API)
- [ ] Документація в `docs/` оновлена (якщо змінились правила, збірка чи архітектура)
- [ ] Для `vendor/`: правки позначені `// ADVENT PATCH:`, оновлено `vendor/README.md` (а для нової бібліотеки — також `THIRD_PARTY_LICENSES.md`, `docs/Libraries.md` і `third_party` у `.github/workflows/release.yml`)
- [ ] Для важливого рішення: додано ADR у `docs/decisions/`
