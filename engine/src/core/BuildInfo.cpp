#include "advent/core/BuildInfo.hpp"

#include "advent/core/Version.hpp"

#include "core/GitCommit.hpp"

#include <volk.h>

#include <GLFW/glfw3.h>
#include <glm/fwd.hpp>
#include <spdlog/fmt/fmt.h>
#include <spdlog/version.h>
#include <vk_mem_alloc.h>

#include <cstdint>
#include <mutex>

namespace advent::core {

namespace {

std::string vulkanVersionString(std::uint32_t version) {
	return fmt::format("{}.{}.{}", VK_API_VERSION_MAJOR(version), VK_API_VERSION_MINOR(version),
	                   VK_API_VERSION_PATCH(version));
}

constexpr std::string_view platformName() {
#if defined(_WIN32)
	return "Windows";
#elif defined(__APPLE__)
	return "macOS";
#elif defined(__linux__)
	return "Linux";
#else
	return "Unknown";
#endif
}

std::string compilerName() {
#if defined(__clang__) && defined(__apple_build_version__)
	return fmt::format("Apple Clang {}.{}.{}", __clang_major__, __clang_minor__, __clang_patchlevel__);
#elif defined(__clang__)
	return fmt::format("Clang {}.{}.{}", __clang_major__, __clang_minor__, __clang_patchlevel__);
#elif defined(__GNUC__)
	return fmt::format("GCC {}.{}.{}", __GNUC__, __GNUC_MINOR__, __GNUC_PATCHLEVEL__);
#elif defined(_MSC_VER)
	return fmt::format("MSVC {}.{}.{}", _MSC_FULL_VER / 10000000, (_MSC_FULL_VER / 100000) % 100,
	                   _MSC_FULL_VER % 100000);
#else
	return "Unknown";
#endif
}

} // namespace

BuildInfo buildInfo() {
	return BuildInfo{
		.version = kEngineVersionString,
		.gitCommit = detail::gitCommit(),
		.config = ADVENT_BUILD_CONFIG,
		.platform = platformName(),
		.compiler = compilerName(),
	};
}

std::vector<LibraryInfo> libraries() {
	return {
		{.name = "Vulkan headers", .version = vulkanVersionString(VK_HEADER_VERSION_COMPLETE)},
		{.name = "volk", .version = std::to_string(VOLK_HEADER_VERSION)},
		{.name = "VulkanMemoryAllocator", .version = vulkanVersionString(VMA_VERSION)},
		{.name = "GLFW",
		 .version = fmt::format("{}.{}.{}", GLFW_VERSION_MAJOR, GLFW_VERSION_MINOR, GLFW_VERSION_REVISION)},
		{.name = "GLM", .version = fmt::format("{}.{}.{}", GLM_VERSION_MAJOR, GLM_VERSION_MINOR, GLM_VERSION_PATCH)},
		{.name = "spdlog", .version = fmt::format("{}.{}.{}", SPDLOG_VER_MAJOR, SPDLOG_VER_MINOR, SPDLOG_VER_PATCH)},
	};
}

std::optional<std::string> vulkanLoaderVersion() {
	static std::mutex probeMutex;
	const std::scoped_lock lock(probeMutex);

	// Never finalize volk if the renderer has already loaded Vulkan function pointers.
	if (vkGetInstanceProcAddr != nullptr) {
		const std::uint32_t version = volkGetInstanceVersion();
		return version != 0 ? std::optional<std::string>(vulkanVersionString(version)) : std::nullopt;
	}
	// Probe at most once before renderer init to avoid repeated dlopen/dlclose cycling of the Vulkan loader.
	static const std::optional<std::string> kProbedVersion = [] -> std::optional<std::string> {
		if (volkInitialize() != VK_SUCCESS) {
			return std::nullopt;
		}
		const std::uint32_t version = volkGetInstanceVersion();
		volkFinalize();
		if (version == 0) {
			return std::nullopt;
		}
		return vulkanVersionString(version);
	}();
	return kProbedVersion;
}

} // namespace advent::core
