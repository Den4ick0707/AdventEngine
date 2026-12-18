# AdventEngine

[![CI](https://github.com/Den4ick0707/AdventEngine/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/Den4ick0707/AdventEngine/actions/workflows/ci.yml)
[![Docs](https://github.com/Den4ick0707/AdventEngine/actions/workflows/docs.yml/badge.svg?branch=dev)](https://den4ick0707.github.io/AdventEngine/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/Den4ick0707/AdventEngine/blob/dev/LICENSE)

Кросплатформний ігровий рушій на **C++23** і **Vulkan** для Linux, macOS та Windows.

У цьому репозиторії живуть ядро рушія (`engine/`), майбутній редактор (`editor/`) та експериментальні міні-застосунки (`apps/`). Ігри створюються в окремих репозиторіях і підключають `Advent::Engine` як залежність.

## Швидкий старт

```bash
git clone git@github.com:Den4ick0707/AdventEngine.git
cd AdventEngine
./advent setup      # один раз: git-хуки, шаблон коміту, Git LFS, перевірка інструментів
./advent doctor     # повна діагностика інструментів, git і Vulkan
./advent build      # зібрати рушій, sandbox і тести (debug)
./advent run        # запустити sandbox
./advent test       # юніт-тести
```

На Windows — ті самі команди через `.\advent`. Для збірки **не потрібен Vulkan SDK** (заголовки й `volk` лежать у `vendor/`).

## Платформи

| Платформа | Компілятор | Графіка | Стан CI |
|---|---|---|---|
| Linux (x86_64) | GCC 14+, Clang 18+ | Vulkan (Wayland + X11) | ✅ |
| macOS (Apple Silicon) | Apple Clang (Xcode 16+) | Vulkan через MoltenVK | ✅ |
| Windows (x64) | MSVC (VS 2022 17.10+) | Vulkan | ✅ |

## Документація

Уся документація лежить у [docs/](docs/README.md) і автоматично публікується на [GitHub Pages](https://den4ick0707.github.io/AdventEngine/):

- [Дорожня карта](docs/Roadmap.md) — фази розробки рушія (`core` → `platform` → `renderer` → `editor` → `1.0`)
- [Налаштування робочого місця](docs/Tooling.md) — інструменти, Neovim, Xcode, git-хуки
- [Збірка і пресети](docs/Building.md) — CMake Presets, опції, санітайзери, ccache
- [Командний рядок `./advent`](docs/Cli.md) — усі команди для щоденної роботи
- [Архітектура](docs/Architecture.md) — структура папок, цілі збірки та модулі
- [Стиль коду](docs/style/README.md) — C++, CMake, шейдери, тести, ресурси
- [Робота з Git](docs/GitWorkflow.md) — гілки, Conventional Commits, PR, правила злиття
- [Журнал рішень (ADR)](docs/decisions/README.md) — чому обрано саме ці технології та підходи

## Ліцензія

Поширюється за ліцензією [MIT](https://github.com/Den4ick0707/AdventEngine/blob/dev/LICENSE). Ліцензії сторонніх бібліотек — у [THIRD_PARTY_LICENSES.md](https://github.com/Den4ick0707/AdventEngine/blob/dev/THIRD_PARTY_LICENSES.md), реєстр версій і правок — у [vendor/README.md](vendor/README.md).
