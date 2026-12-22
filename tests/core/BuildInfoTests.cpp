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
	CHECK(info.config != "Unknown");
	CHECK_FALSE(info.platform.empty());
	CHECK(info.platform != "Unknown");
	CHECK_FALSE(info.compiler.empty());
	CHECK(info.compiler != "Unknown");
}

TEST_CASE("Every linked library reports a name and version") {
	const auto libraries = advent::core::libraries();
	REQUIRE_FALSE(libraries.empty());
	for (const auto& library : libraries) {
		CAPTURE(library.name);
		CHECK_FALSE(library.name.empty());
		CHECK_FALSE(library.version.empty());
	}
}

TEST_CASE("Version default-initializes to zero and supports equality and ordering") {
	constexpr advent::core::Version kDefault{};
	constexpr advent::core::Version kV010{.major = 0, .minor = 1, .patch = 0};
	constexpr advent::core::Version kV011{.major = 0, .minor = 1, .patch = 1};
	constexpr advent::core::Version kV100{.major = 1, .minor = 0, .patch = 0};

	CHECK(kDefault.major == 0);
	CHECK(kDefault.minor == 0);
	CHECK(kDefault.patch == 0);
	CHECK(kDefault == advent::core::Version{.major = 0, .minor = 0, .patch = 0});
	CHECK(kDefault != kV010);
	CHECK(kDefault < kV010);
	CHECK(kV010 < kV011);
	CHECK(kV011 < kV100);
	CHECK(kV100 > kV011);
}

TEST_SUITE_END();

TEST_SUITE_BEGIN("core.gpu");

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
