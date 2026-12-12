# 0003. Платформи: Linux, Windows, macOS

- **Статус:** Прийнято
- **Дата:** 2026-12-12

## Контекст

Рушій на Vulkan. Треба визначити, під які ОС збираємо і що перевіряє CI.

## Рішення

Підтримуємо **Linux, Windows і macOS**. CI збирає й тестує на всіх трьох.

## Наслідки

- **macOS:** Vulkan працює через MoltenVK (трансляція у Metal).
  - Для **запуску** на Mac потрібен MoltenVK (`brew install molten-vk` або Vulkan SDK).
  - При створенні `VkInstance` на macOS вмикаються `VK_KHR_portability_enumeration`
    і прапорець `VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR`; пристрій — з `VK_KHR_portability_subset`.
  - Деяких можливостей Vulkan на MoltenVK немає (наприклад, geometry shaders) — рендер не повинен
    вимагати їх обов'язково.
- **Збірка без Vulkan SDK:** використовуємо `Vulkan-Headers` + `volk` з `vendor/` (volk завантажує
  Vulkan динамічно), тож для компіляції SDK не потрібен на жодній платформі.
- Код, специфічний для ОС, ізольований у модулі `platform`.
- Шляхи — лише через `std::filesystem`; кінці рядків у репозиторії — LF (`.gitattributes`).
