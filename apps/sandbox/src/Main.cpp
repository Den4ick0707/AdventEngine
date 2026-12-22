#include "advent/core/BuildInfo.hpp"

#include <cstddef>
#include <exception>
#include <format>
#include <iostream>
#include <span>
#include <string_view>

int main(int argc, char** argv) {
	try {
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
		std::cout << std::format("AdventEngine {} ({}, {}, {}), commit {}\n", info.version, info.config, info.platform,
		                         info.compiler, info.gitCommit);

		for (const auto& library : advent::core::libraries()) {
			std::cout << std::format("  {:<22} {}\n", library.name, library.version);
		}

		if (const auto loader = advent::core::vulkanLoaderVersion()) {
			std::cout << std::format("Vulkan loader: {}\n", *loader);
		} else {
			std::cerr
			    << "Vulkan loader not found: install a GPU driver (macOS: brew install vulkan-loader molten-vk)\n";
		}

		if (infoOnly) {
			return 0;
		}
		return 0;
	} catch (const std::exception& e) {
		std::cerr << "Unhandled exception: " << e.what() << '\n';
		return 1;
	}
}
