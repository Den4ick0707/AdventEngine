#pragma once

#include <optional>
#include <string>
#include <string_view>
#include <vector>

namespace advent::core {

/// @brief Name and version of a third-party library the engine is built with.
/// @ingroup Core
struct LibraryInfo {
	std::string_view name; ///< Library name, e.g. "GLFW".
	std::string version;   ///< Version the engine was compiled against.
};

/// @brief How this engine binary was built.
/// @ingroup Core
struct BuildInfo {
	std::string_view version;   ///< Engine version, e.g. "0.1.0".
	std::string_view gitCommit; ///< Clean short commit hash at build time (no "-dirty"), or "unknown".
	std::string_view config;    ///< Build configuration: Debug, Release, RelWithDebInfo, or "Unknown".
	std::string_view platform;  ///< Linux, macOS, Windows, or "Unknown".
	std::string compiler;       ///< Compiler name and version, or "Unknown".
};

/// @brief Returns information about the current build.
/// @return Version, git commit, configuration, platform and compiler of this binary.
/// @ingroup Core
[[nodiscard]] BuildInfo buildInfo();

/// @brief Versions of the third-party libraries compiled into the engine.
/// @return One entry per library, in no particular order.
/// @ingroup Core
[[nodiscard]] std::vector<LibraryInfo> libraries();

/// @brief Version of the Vulkan loader installed in the system.
/// @return The version as "1.4.363", or std::nullopt if no Vulkan loader is available.
/// @note Safe to call before or after the renderer initializes Vulkan, but must not run concurrently with renderer
///       Vulkan initialization or shutdown.
/// @ingroup Core
[[nodiscard]] std::optional<std::string> vulkanLoaderVersion();

} // namespace advent::core
