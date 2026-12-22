# 0003. Платформи: Linux, Windows, macOS

- **Статус:** Прийнято
- **Дата:** 2026-12-12 *(оновлено: 2026-12-23)*

## Контекст

Рушій базується на Vulkan 1.3+. Потрібно чітко визначити підтримувані ОС, архітектури та вимоги до збірки й CI.

## Рішення

Підтримуємо **Linux (x64, GCC/Clang)**, **macOS (Apple Silicon / arm64, Apple Clang + MoltenVK)** та
**Windows (x64, MSVC)**. CI збирає й проганяє CPU-тести на всіх трьох платформах.

## Наслідки

- **macOS (Apple Silicon):** Vulkan працює через MoltenVK (трансляція у Metal).
  - Для **запуску** на Mac потрібні `vulkan-loader` і `molten-vk` (`brew install vulkan-loader molten-vk` або Vulkan SDK);
    `cmake/ProjectDefaults.cmake` додає `/opt/homebrew/lib` до `BUILD_RPATH` для локальної збірки, щоб `volkInitialize()`
    знаходив `libvulkan.1.dylib`.
  - При створенні `VkInstance` на macOS вмикаються `VK_KHR_portability_enumeration` і прапорець
    `VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR`; на пристрої — `VK_KHR_portability_subset`.
  - Можливості, відсутні в MoltenVK (наприклад, geometry shaders), не можуть бути обов'язковими для рендерера.
- **Збірка без Vulkan SDK:** `Vulkan-Headers` і `volk` лежать у `vendor/` (`volk` завантажує драйвер динамічно),
  тому для компіляції Vulkan SDK не потрібен на жодній ОС.
- Платформо-залежний код ізольований у модулі `platform`.
- Шляхи — лише через `std::filesystem`; кінці рядків у наших файлах — LF (`.gitattributes`), на MSVC увімкнено `/utf-8`.
