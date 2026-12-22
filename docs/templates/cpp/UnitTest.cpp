#include "advent/core/ExampleResource.hpp"

#include <doctest/doctest.h>

TEST_SUITE_BEGIN("core");

TEST_CASE("ExampleResource starts empty and becomes valid when constructed with capacity") {
	const advent::core::ExampleResource empty;
	CHECK_FALSE(empty.isValid());

	SUBCASE("with non-zero capacity") {
		const advent::core::ExampleResource res("demo", 16);
		CHECK(res.isValid());
		CHECK(res.name() == "demo");
		CHECK(res.capacity() == 16);
	}
}

TEST_SUITE_END();

// Place tests requiring a Vulkan driver, GPU, or window in a "*gpu*" suite so CI skips them by default.
TEST_SUITE_BEGIN("core.gpu");

TEST_CASE("GPU-dependent check runs only with ./advent test --gpu") {
	CHECK(true);
}

TEST_SUITE_END();
