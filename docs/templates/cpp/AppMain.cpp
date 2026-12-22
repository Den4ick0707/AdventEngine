#include "advent/core/BuildInfo.hpp"

#include <exception>
#include <format>
#include <iostream>

int main() {
	try {
		const auto info = advent::core::buildInfo();
		std::cout << std::format("example -- AdventEngine {} ({})\n", info.version, info.config);
		return 0;
	} catch (const std::exception& e) {
		std::cerr << "Unhandled exception: " << e.what() << '\n';
		return 1;
	}
}
