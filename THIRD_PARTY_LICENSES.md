# Ліцензії сторонніх бібліотек

AdventEngine поширюється за ліцензією MIT ([LICENSE](LICENSE)) і містить код сторонніх бібліотек.
Їхні ліцензії вимагають зберігати повідомлення про авторські права: при поширенні рушія чи гри
на ньому разом із програмою треба додавати тексти ліцензій зі списку нижче.

| Бібліотека | Ліцензія | Текст ліцензії | Потрапляє в програму |
|---|---|---|---|
| Vulkan-Headers | Apache-2.0 або MIT | [NOTICE](vendor/Vulkan-Headers/LICENSE.md), [Apache-2.0](vendor/Vulkan-Headers/LICENSES/Apache-2.0.txt), [MIT](vendor/Vulkan-Headers/LICENSES/MIT.txt) | ✅ |
| volk | MIT | [vendor/volk/LICENSE.md](vendor/volk/LICENSE.md) | ✅ |
| VulkanMemoryAllocator | MIT | [vendor/VulkanMemoryAllocator/LICENSE.txt](vendor/VulkanMemoryAllocator/LICENSE.txt) | ✅ |
| GLFW | zlib (на Linux також MIT-протоколи Wayland) | [vendor/glfw/LICENSE.md](vendor/glfw/LICENSE.md), `vendor/glfw/deps/wayland/*.xml` | ✅ |
| GLM | MIT (або Happy Bunny) | [vendor/glm/copying.txt](vendor/glm/copying.txt) | ✅ |
| spdlog (з fmt) | MIT | [vendor/spdlog/LICENSE](vendor/spdlog/LICENSE), [fmt.license.rst](vendor/spdlog/include/spdlog/fmt/bundled/fmt.license.rst) | ✅ |
| stb_image | MIT або public domain | [vendor/stb/LICENSE](vendor/stb/LICENSE) | ✅ |
| doctest | MIT | [vendor/doctest/LICENSE.txt](vendor/doctest/LICENSE.txt) | ❌ лише тести |
| doxygen-awesome-css | MIT | [vendor/doxygen-awesome-css/LICENSE](vendor/doxygen-awesome-css/LICENSE) | ❌ лише документація |
| Зовнішні ШІ-скіли (`superpowers`, `low-level-dev-skills`) | MIT | [`.agents/external-skills/README.md`](.agents/external-skills/README.md), [`LICENSE-superpowers.txt`](.agents/external-skills/licenses/LICENSE-superpowers.txt), [`LICENSE-low-level-dev-skills.txt`](.agents/external-skills/licenses/LICENSE-low-level-dev-skills.txt) | ❌ лише ШІ-скіли |

Нова бібліотека → рядок тут і у [vendor/README.md](vendor/README.md).
Релізні архіви (`.github/workflows/release.yml`) збирають ці тексти в один файл `THIRD_PARTY_LICENSES.txt` автоматично.
