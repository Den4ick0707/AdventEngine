#include "advent/core/BuildInfo.hpp"

#include <spdlog/spdlog.h>

#include <cstddef>
#include <span>
#include <string_view>

int main(int argc, char** argv) {
	bool infoOnly = false;
	const std::span<char*> args(argv, static_cast<std::size_t>(argc));
	for (const char* rawArg : args.subspan(1)) {
		const std::string_view arg(rawArg);
		if (arg == "--info" || arg == "--headless") {
			infoOnly = true;
		}
	}

	const auto info = advent::core::buildInfo();
	spdlog::info("${name} — AdventEngine {} ({}, {}, {})", info.version, info.config, info.platform, info.compiler);

	if (infoOnly) {
		return 0;
	}
	// TODO(author): implement ${name} demo loop.
	return 0;
}
