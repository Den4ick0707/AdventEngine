# Робота з Git

## Гілки

| Гілка             | Призначення                                           | Хто пише                |
| ----------------- | ----------------------------------------------------- | ----------------------- |
| `main`            | Стабільні версії. Кожен коміт тут — реліз             | Merge з `dev` або hotfix PR `fix/*` |
| `dev`             | Інтеграційна гілка: тут збирається вся поточна робота | Лише через pull request |
| `feature/<назва>` | Нова функціональність                                 | Автор                   |
| `fix/<назва>`     | Виправлення бага                                      | Автор                   |
| `docs/<назва>`    | Лише документація                                     | Автор                   |
| `chore/<назва>`   | Збірка, CI, оновлення `vendor/`, налаштування         | Автор                   |

Назва гілки — коротко, англійською, через дефіс: `feature/vulkan-swapchain`, `fix/window-resize-crash`.

Гілка створюється від `dev` і повертається в `dev` через pull request:

```
dev ──●──────────●────────────●──── (merge PR)
       \        /            /
        ●──●──●  feature/a  /
         \                 /
          ●──●──●──●──●──●  feature/b
```

`dev` → `main` — коли набралась стабільна версія: merge + тег `v0.1.0`. Для критичних виправлень у вже випущеній версії (hotfix) дозволено гілку `fix/<назва>` від `main` → PR у `main` → патч-тег → зворотний merge `main` → `dev` (див. [Versioning.md](Versioning.md)).

## Коміти

Формат — [Conventional Commits](https://www.conventionalcommits.org/), **англійською**:

```
<тип>(<модуль>)!: <що зроблено, з малої літери, без крапки>

<необов'язково: чому і як, детальніше>
```

| Тип | Коли |
|---|---|
| `feat` | Нова можливість |
| `fix` | Виправлення бага |
| `refactor` | Зміна коду без зміни поведінки |
| `perf` | Оптимізація |
| `test` | Тести |
| `docs` | Документація |
| `build` | CMake, пресети, компілятори |
| `ci` | GitHub Actions |
| `vendor` | Додавання / оновлення / правка сторонньої бібліотеки |
| `chore` | Інше дрібне (конфіги, `.gitignore`) |

Модулі (необов'язкові): `core`, `platform`, `renderer`, `sandbox`, `tests`, `tools`, `ci`, `docs`, `build`, `release`, а для `vendor` — назва бібліотеки в нижньому регістрі (наприклад, `vulkan-headers`). Допустимі маркер `!` для ламання API, `ADVENT PATCH` з великої літери та жорсткий ліміт заголовка — 100 символів (бажано до 72).

Приклади:

```
feat(renderer): add swapchain recreation on window resize
fix(platform): prevent crash when monitor is disconnected
vendor(glfw): update to 3.5.1
vendor(vulkan-headers): ADVENT PATCH restore upstream Apache-2.0 header
docs(style): describe include order
```

Правила:
- **Один коміт — одна логічна зміна.** Форматування, рефакторинг і нова фіча — окремими комітами.
- **Зміни в `vendor/` — окремими комітами** від нашого коду (див. [ADR 0001](decisions/0001-vendor-sources.md)).
- **Жодних трейлерів `Co-Authored-By:` або AI-атрибуції у комітах чи описах PR** — список авторів ведеться в `AUTHORS.md`; хук `commit-msg`, `ci.yml` і `pr-title.yml` автоматично блокують `Co-Authored-By:`, `Assisted-by:`, `Generated with/by ...` та URL сесій `claude.ai/code/`.
- **Зміни, що ламають API у Squash-PR**, обов'язково позначаємо `!` у заголовку PR (наприклад, `feat(core)!: ...`), бо GitHub налаштований на `squash_merge_commit_message: BLANK` і тіло PR не копіюється в історію `dev`.
- Не комітити згенеровані файли, збірку, `compile_commands.json`, особисті налаштування IDE.

### Шаблон коміту

У корені лежить `.gitmessage` — підказка формату, яка відкривається в редакторі при `git commit`.
Вмикається разом із хуками один раз у кожному клоні: `./advent setup`.

Формат повідомлення перевіряє хук `commit-msg`: коміт `fixed stuff` не пройде.
Перед комітом хук `pre-commit` форматує змінені файли (див. [Tooling.md](Tooling.md), розділ 3 «Git-хуки»).

## Pull request

Опис PR заповнюється за шаблоном `.github/pull_request_template.md` — GitHub підставляє його сам.

1. Гілка актуальна з `dev` (`git rebase dev` або `git merge dev`).
2. Локально: пройдено `./advent check` (форматування, правила репозиторію, тести CLI, збірка з `-W`, юніт-тести, ASan/UBSan, `clang-tidy` і Doxygen strict).
3. PR у `dev` з описом: **що** змінено і **чому**; посилання на issue, якщо є.
4. CI зелений на всіх платформах (включно з перевіркою заголовка PR, форматуванням, Doxygen і `clang-tidy`).
5. Стратегія злиття:
   - **Звичайні PR** (`feature/*`, `fix/*`, `docs/*`, `chore/*`) у `dev` — **Squash merge**: у `dev` потрапляє один акуратний коміт на PR. Заголовок PR пишемо у форматі Conventional Commits — він стане повідомленням коміту (перевіряється в CI).
   - **PR зі змінами `vendor/` (`git subtree add/pull`)** у `dev` та **релізні PR `dev` → `main`** — лише **Merge commit**: squash знищив би метадані `git-subtree-dir`/`git-subtree-split` (і зламав би майбутні `git subtree pull`) або розірвав спільну історію між `dev` і `main`.
6. Гілку після злиття видаляємо (GitHub робить це автоматично).

У кожному PR CI автоматично додає в Step Summary нагадування про правильну стратегію злиття (`Squash and merge` vs `Create a merge commit`). Чернетку записів для `CHANGELOG.md` можна згенерувати командою `./advent changelog`.

## Issues

Нове issue створюється лише через форму (порожні вимкнені), шаблони — у `.github/ISSUE_TEMPLATE/`:

| Форма | Коли | Мітка |
|---|---|---|
| 🐞 Баг | Щось падає, працює не так або не збирається | `bug` |
| ✨ Нова можливість | Ідея чи запит на функціональність | `enhancement` |
| 🛠️ Задача | Рефакторинг, оновлення бібліотеки, налаштування, документація | `task` |
| 📐 Архітектурне рішення (ADR) | Пропозиція нової архітектури, бібліотеки, API чи процесу | `task` |

## Захист гілок (GitHub Rulesets)

Settings → Rules → Rulesets для `main`, `dev`, `Protect release tags` (`v*.*.*`) і `branch-naming-ruleset` (налаштовується автоматично через `tools/setup_github.py`):
- заборонити прямий push, force-push і видалення захищених гілок та релізних тегів `v*.*.*`;
- вимагати проходження всіх обов'язкових перевірок CI (`PR Title`, `Checks (Format, Docs, CLI)`, `Linux (GCC)`, `Linux (Clang + Tidy)`, `macOS (Apple Silicon)`, `Windows (MSVC)`);
- дозволяти лише назви гілок `dev`, `main`, `feature/*`, `fix/*`, `docs/*`, `chore/*` і `dependabot/**`;
- для **`dev` і `main`** діє спільний ruleset: 1 approve, скидання застарілих рев'ю при push, закриття всіх review-тредів (із правом bypass для адміністратора в екстрених випадках);
- для `dev` дозволено `Squash` і `Merge commit`; для `main` ruleset примусово дозволяє **лише `Merge commit`** (релізні PR із `dev` або hotfix PR `fix/*` від `main` із подальшим зворотним merge `main` → `dev`, див. [Versioning.md](Versioning.md)).
