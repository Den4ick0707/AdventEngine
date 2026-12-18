#include "advent/core/BuildInfo.hpp"

#include <spdlog/spdlog.h>

#include <cstddef>
#include <span>
#include <string_view>

int main(int argc, char** argv) {
	bool infoOnly = false;
	const std::size_t argCount = (argc > 0 && argv != nullptr) ? static_cast<std::size_t>(argc) : 0;
	const std::span<char*> args(argv, argCount);
	if (args.size() > 1) {
		for (const char* rawArg : args.subspan(1)) {
			if (rawArg == nullptr) {
				continue;
			}
			const std::string_view arg(rawArg);
			if (arg == "--info" || arg == "--headless") {
				infoOnly = true;
			}
		}
	}

	const auto info = advent::core::buildInfo();
	spdlog::info("AdventEngine {} ({}, {}, {}), commit {}", info.version, info.config, info.platform, info.compiler,
	             info.gitCommit);

	for (const auto& library : advent::core::libraries()) {
		spdlog::info("  {:<22} {}", library.name, library.version);
	}

	if (const auto loader = advent::core::vulkanLoaderVersion()) {
		spdlog::info("Vulkan loader: {}", *loader);
	} else {
		spdlog::warn("Vulkan loader not found: install a GPU driver (macOS: brew install vulkan-loader molten-vk)");
	}

	if (infoOnly) {
		return 0;
	}
	return 0;
}
