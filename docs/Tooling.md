# Інструменти і налаштування робочого місця

## 1. Перший запуск після клонування

```bash
git clone git@github.com:Den4ick0707/AdventEngine.git
cd AdventEngine
./advent setup          # Windows (PowerShell / cmd): .\advent setup
```

`./advent setup`:
- вмикає git-хуки з `.githooks/` і шаблон коміту `.gitmessage`;
- перевіряє, які інструменти встановлені, а яких бракує.

Команду безпечно запускати повторно. Повна перевірка середовища, включно з Vulkan і GPU: `./advent doctor`.

Усі команди `./advent` описані в [Cli.md](Cli.md).

## 2. Інструменти

| Інструмент | Навіщо | Обов'язковий |
|---|---|---|
| **Python** 3.9+ | Інструмент `./advent` | ✅ |
| **git** | Контроль версій | ✅ |
| **CMake** 3.25+, **Ninja** | Збірка | ✅ |
| Компілятор C++23 | GCC 14+ / Clang 18+ / MSVC 19.40+ (VS 2022 17.10+) / Xcode 16+ | ✅ |
| **clang-format** 23.x | Форматування C++ (хук і CI; однакова версія через `uv`) | ✅ |
| **cmake-format** (cmakelang) | Форматування CMake (хук і CI) | ✅ |
| clang-tidy, clangd | Аналіз коду, автодоповнення в редакторі | Рекомендовано |
| glslc (shaderc) | Компіляція шейдерів | Рекомендовано |
| ccache, mold (Linux) | Кеш компіляції і швидкий лінкер | Рекомендовано |
| Doxygen 1.9.8+ + Graphviz | HTML-документація | За потреби |
| GitHub CLI (`gh`) | Налаштування GitHub Rulesets (`tools/setup_github.py`) та CI | За потреби |
| MoltenVK | Запуск Vulkan на macOS | Лише macOS |

> **Одна мажорна версія `clang-format` у всіх (23.x).** Різні версії можуть форматувати трохи по-різному —
> тоді хук у одного учасника «переформатовує» код іншого. Встановлюй `clang-format` через `uv`
> (`uv tool install "clang-format==23.*"`): так Linux, macOS, Windows і CI використовують ідентичний бінарник.
> `./advent` ставить `~/.local/bin` на початок `PATH`, тому зафіксована версія автоматично має пріоритет над системною.

### Встановлення

**Arch Linux**
```bash
sudo pacman -S python git cmake ninja clang shaderc vulkan-tools vulkan-validation-layers ccache mold doxygen graphviz github-cli uv
uv tool install "clang-format==23.*"
uv tool install "cmakelang[YAML]==0.6.13"
```

**Ubuntu / Debian**
```bash
sudo apt install python3 git cmake ninja-build g++-14 clang clang-tidy clangd glslc vulkan-tools vulkan-validationlayers \
  libwayland-dev libxkbcommon-dev xorg-dev wayland-protocols ccache doxygen graphviz gh
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install "clang-format==23.*"
uv tool install "cmakelang[YAML]==0.6.13"
```
На Ubuntu 24.04 системний `g++` — це GCC 13 (нижче за мінімум GCC 14). Щоб `./advent build` за замовчуванням бачив GCC 14, налаштуй альтернативу (`sudo update-alternatives --install /usr/bin/gcc gcc /usr/bin/gcc-14 100 --slave /usr/bin/g++ g++ /usr/bin/g++-14`) або збирай через `./advent build --compiler=clang`.

**macOS** ([Homebrew](https://brew.sh/))
```bash
xcode-select --install          # компілятор, git і python3
brew install cmake ninja llvm shaderc doxygen graphviz vulkan-loader molten-vk vulkan-tools ccache gh uv
uv tool install "clang-format==23.*"
uv tool install "cmakelang[YAML]==0.6.13"
```
`clang-tidy` і `clangd` входять до `llvm` (шлях `$(brew --prefix llvm)/bin`, хуки знаходять його самі).
На Apple Silicon CMake автоматично додає `/opt/homebrew/lib` до `BUILD_RPATH` виконуваних цілей; для шарів валідації Vulkan (`VK_LAYER_KHRONOS_validation`) встанови [Vulkan SDK](https://vulkan.lunarg.com/).

**Windows** ([winget](https://learn.microsoft.com/windows/package-manager/))
```powershell
winget install Python.Python.3.12 Git.Git GitHub.cli Kitware.CMake Ninja-build.Ninja LLVM.LLVM ccache.ccache DimitriVanHeesch.Doxygen Graphviz.Graphviz astral-sh.uv
uv tool install "clang-format==23.*"
uv tool install "cmakelang[YAML]==0.6.13"
```
Компілятор — Visual Studio 2022 17.10+ / MSVC 19.40+ (workload «Desktop development with C++»). Для `glslc` і `vulkaninfo` встанови [Vulkan SDK](https://vulkan.lunarg.com/).
Для симлінка `.claude/skills` увімкни Developer Mode у Windows **та** `git config --global core.symlinks true` (інакше агенти мають читати скіли напряму з `.agents/skills/`).

> `uv` — менеджер Python-інструментів, ставить `clang-format==23.*` і `cmakelang[YAML]==0.6.13` в ізольовані середовища.
> Альтернатива — `pipx install "clang-format==23.*"` та `pipx install "cmakelang[YAML]==0.6.13"`.

## 3. Git-хуки

Лежать у `.githooks/`, вмикаються через `./advent setup` (`git config core.hooksPath .githooks`).
Самі хуки — однорядкові обгортки: логіка — у `./advent hook` (`tools/advent/commands/hook.py`),
тому однаково працює на всіх ОС.

| Хук | Що робить |
|---|---|
| `pre-commit` | Перевіряє застейджені файли: ліміт розміру ≤ 5 МБ (поза `vendor/`), заборонені вихідники (`.blend`, `.psd`, `.kra`, `.spp`), `snake_case` у папках ресурсів, межі `engine/` (застейджені блоби — без `throw` і приватних/відносних заголовків у публічному API) та ізоляцію комітів `vendor/<lib>/`. Форматує застейджені C++ і CMake файли (блокує коміт, якщо бракує форматерів або файл частково застейджений) |
| `commit-msg` | Перевіряє формат Conventional Commits (ліміт заголовка 100 символів, бажано до 72) та блокує `Co-Authored-By:` і AI-атрибуцію на всіх комітах включно з merge (див. [GitWorkflow.md](GitWorkflow.md)) |

Хуки працюють і з GUI-клієнтів (Xcode, Fork, GitKraken). Код у `vendor/` не форматується.

Пропустити хуки один раз (лише якщо справді треба): `git commit --no-verify`.
CI перевіряє те саме, тож пропущене форматування все одно буде видно в PR.

## 4. Командний рядок `./advent`

Збірка, форматування, перевірки, документація — однією командою на всіх ОС. Див. [Cli.md](Cli.md).

## 5. Редактори

Усі редактори автоматично отримують базові налаштування (таби, LF, UTF-8) з `.editorconfig`.

Для автодоповнення та навігації кодом clangd потрібен `compile_commands.json`. Його генерує CMake,
а `./advent ide nvim` кладе посилання на нього в корінь репозиторію. Після цього `./advent build` з іншим
пресетом сам оновлює посилання (а якщо активне `-clang-` посилання — захищає його від перезапису GCC/ASan-збіркою).

### Neovim

Потрібно: Neovim 0.11+ (EditorConfig вбудований, `vim.lsp.config`), `clangd`, плагіни `nvim-lspconfig` і `conform.nvim`.

```lua
-- LSP: clangd з clang-tidy
vim.lsp.config("clangd", {
	cmd = {
		"clangd",
		"--clang-tidy",
		"--background-index",
		"--header-insertion=never",
		"--completion-style=detailed",
	},
})
vim.lsp.enable("clangd")

-- Форматування при збереженні тими ж інструментами, що й хуки
require("conform").setup({
	formatters_by_ft = {
		c = { "clang-format" },
		cpp = { "clang-format" },
		cmake = { "cmake_format" },
	},
	format_on_save = { timeout_ms = 1000, lsp_format = "never" },
})
```

`--header-insertion=never` — clangd не додаватиме `#include` сам (порядок контролює clang-format).
Для GLSL можна додати [glsl_analyzer](https://github.com/nolanderc/glsl_analyzer) як LSP.

### Xcode (macOS)

- **Проєкт Xcode генерує CMake:** `./advent ide xcode` створює і відкриває `build/macos-xcode/AdventEngine.xcodeproj`. Файли `.xcodeproj`
  у git не комітимо — їх завжди можна перегенерувати.
- **Таби та відступи:** Xcode 16+ читає `.editorconfig` сам. У старших версіях — вручну:
  Settings → Text Editing → Indentation: *Prefer indent using: Tabs*, *Tab width: 4*, *Indent width: 4*.
- **clang-format у Xcode не вбудований.** Форматування робить `pre-commit`-хук під час коміту —
  і з термінала, і з вікна Source Control у Xcode. Відформатувати вручну: `./advent format`.
- **clang-tidy** у Xcode теж немає — його попередження видно в CI або через `./advent lint` у терміналі.
- Шаблон коміту `.gitmessage` Xcode не показує, але `commit-msg`-хук усе одно перевіряє формат повідомлення.
- Для запуску Vulkan потрібні loader і MoltenVK (`brew install vulkan-loader molten-vk`).

## 6. ШІ-агенти

Інструкції для ШІ-агентів живуть у `AGENTS.md` (плюс `engine/AGENTS.md`, `tools/AGENTS.md`),
`CLAUDE.md` і `.claude/settings.json` (вимкнена AI-атрибуція та базові `permissions.deny`). Спільні
проєктні скіли — у `.agents/skills/` (симлінк `.claude/skills/`), аудовані зовнішні — у
`.agents/external-skills/`. Рішення — [ADR 0011](decisions/0011-ai-agents-and-skills.md).
