#pragma once

#include "advent/core/Version.hpp"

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
	std::string_view gitCommit; ///< Short commit hash at build time, or "unknown".
	std::string_view config;    ///< Build configuration: Debug, Release or RelWithDebInfo.
	std::string_view platform;  ///< Linux, macOS or Windows.
	std::string compiler;       ///< Compiler name and version.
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
/// @note Safe to call both before and after the renderer initializes Vulkan.
/// @ingroup Core
[[nodiscard]] std::optional<std::string> vulkanLoaderVersion();

} // namespace advent::core
