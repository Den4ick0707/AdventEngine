#include "advent/core/BuildInfo.hpp"

#include <doctest/doctest.h>

#include <string>

TEST_SUITE_BEGIN("core");

TEST_CASE("Engine version string matches the numeric version") {
	const auto& version = advent::core::kEngineVersion;
	const auto expected =
		std::to_string(version.major) + "." + std::to_string(version.minor) + "." + std::to_string(version.patch);
	CHECK(advent::core::kEngineVersionString == expected);
}

TEST_CASE("Build info describes the current build") {
	const auto info = advent::core::buildInfo();
	CHECK(info.version == advent::core::kEngineVersionString);
	CHECK_FALSE(info.gitCommit.empty());
	CHECK_FALSE(info.config.empty());
	CHECK_FALSE(info.platform.empty());
	CHECK_FALSE(info.compiler.empty());
}

TEST_CASE("Every linked library reports a version") {
	const auto libraries = advent::core::libraries();
	REQUIRE_FALSE(libraries.empty());
	for (const auto& library : libraries) {
		CAPTURE(library.name);
		CHECK_FALSE(library.version.empty());
	}
}

TEST_CASE("vulkanLoaderVersion returns nullopt or a non-empty version string") {
	if (const auto loader = advent::core::vulkanLoaderVersion()) {
		CHECK_FALSE(loader->empty());
		CHECK(loader->find('.') != std::string::npos);
	}
}

TEST_SUITE_END();
