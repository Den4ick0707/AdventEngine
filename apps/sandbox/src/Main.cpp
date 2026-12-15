#include "advent/core/BuildInfo.hpp"

#include <spdlog/spdlog.h>

int main() {
	const auto info = advent::core::buildInfo();
	spdlog::info("AdventEngine {} ({}, {}, {}), commit {}", info.version, info.config, info.platform, info.compiler,
	             info.gitCommit);

	for (const auto& library : advent::core::libraries()) {
		spdlog::info("  {:<22} {}", library.name, library.version);
	}

	if (const auto loader = advent::core::vulkanLoaderVersion()) {
		spdlog::info("Vulkan loader: {}", *loader);
	} else {
		spdlog::warn("Vulkan loader not found: install a GPU driver (macOS: brew install molten-vk)");
	}
	return 0;
}
