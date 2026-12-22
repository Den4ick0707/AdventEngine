#pragma once

#include <compare>
#include <cstdint>

namespace advent::core {

/// @brief Maximum supported priority levels for ExampleConfig.
/// @ingroup Core
inline constexpr std::uint32_t kMaxPriority = 4;

/// @brief Stable numeric identifier type alias.
/// @ingroup Core
using ResourceId = std::uint32_t;

/// @brief Execution mode for an example subsystem.
/// @ingroup Core
enum class ExampleMode : std::uint8_t {
	Disabled = 0, ///< Feature is turned off.
	Standard,     ///< Balanced default behavior.
	Strict,       ///< Extra runtime validation enabled.
};

/// @brief Plain data configuration structure (public fields without m_ prefix).
/// @ingroup Core
struct ExampleConfig {
	ResourceId id = 0;                        ///< Unique identifier assigned by caller.
	ExampleMode mode = ExampleMode::Standard; ///< Active execution mode.
	std::uint32_t priority = 0;               ///< Priority in [0, kMaxPriority].
	bool isEnabled = true;                    ///< Whether processing is enabled.

	/// @brief Compares two configurations for equality.
	/// @return True when all fields match.
	[[nodiscard]] constexpr bool operator==(const ExampleConfig&) const noexcept = default;

	/// @brief Compares two configurations lexicographically.
	/// @return Strong ordering result.
	[[nodiscard]] constexpr auto operator<=>(const ExampleConfig&) const noexcept = default;
};

} // namespace advent::core
