#pragma once

#include <concepts>
#include <cstddef>

namespace advent::core {

namespace detail {

// Symbols inside *::detail are excluded from public Doxygen docs (docs/Doxyfile).
template<std::unsigned_integral T>
[[nodiscard]] constexpr bool isPowerOfTwoImpl(T value) noexcept {
	return value != 0 && (value & (value - 1)) == 0;
}

} // namespace detail

/// @brief Checks whether an unsigned integer is a power of two.
/// @tparam T Unsigned integral type.
/// @param value Value to test.
/// @return True when value is a non-zero power of two.
/// @ingroup Core
template<std::unsigned_integral T>
[[nodiscard]] constexpr bool isPowerOfTwo(T value) noexcept {
	return detail::isPowerOfTwoImpl(value);
}

/// @brief Rounds an unsigned value up to the next multiple of a power-of-two alignment.
/// @param value Value in bytes to align.
/// @param alignment Power-of-two alignment in bytes (must be non-zero).
/// @return Aligned byte offset.
/// @ingroup Core
[[nodiscard]] constexpr std::size_t alignUp(std::size_t value, std::size_t alignment) noexcept {
	return (value + alignment - 1) & ~(alignment - 1);
}

} // namespace advent::core
