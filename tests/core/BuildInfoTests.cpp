#include "advent/core/BuildInfo.hpp"

#include "advent/core/Version.hpp"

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

TEST_CASE("Version default-initializes to zero and supports equality") {
	constexpr advent::core::Version kDefault{};
	CHECK(kDefault.major == 0);
	CHECK(kDefault.minor == 0);
	CHECK(kDefault.patch == 0);
	CHECK(kDefault == advent::core::Version{.major = 0, .minor = 0, .patch = 0});
	CHECK(kDefault != advent::core::Version{.major = 0, .minor = 1, .patch = 0});
}

TEST_CASE("vulkanLoaderVersion returns nullopt or a stable non-empty version string") {
	const auto first = advent::core::vulkanLoaderVersion();
	const auto second = advent::core::vulkanLoaderVersion();
	CHECK(first == second);
	if (first) {
		CHECK_FALSE(first->empty());
		CHECK(first->find('.') != std::string::npos);
	}
}

TEST_SUITE_END();
