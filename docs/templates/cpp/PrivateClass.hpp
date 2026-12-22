#pragma once

// Private engine header template: place under engine/src/<module>/<Class>.hpp.
// Backend headers (<volk.h>, <GLFW/glfw3.h>, <vk_mem_alloc.h>, <stb_image.h>) are allowed ONLY here,
// never inside engine/include/advent/.

#include <cstdint>

namespace advent::core::detail {

class ExampleBackend {
public:
	explicit ExampleBackend(std::uint32_t id) noexcept;

	[[nodiscard]] std::uint32_t id() const noexcept { return m_id; }

private:
	std::uint32_t m_id = 0;
};

} // namespace advent::core::detail
