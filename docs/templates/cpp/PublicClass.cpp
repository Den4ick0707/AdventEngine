#include "advent/core/ExampleResource.hpp"

#include <utility>

namespace advent::core {

ExampleResource::ExampleResource(std::string_view name, std::uint32_t capacity) : m_name(name), m_capacity(capacity) {}

ExampleResource::~ExampleResource() noexcept = default;

ExampleResource::ExampleResource(ExampleResource&& other) noexcept
	: m_name(std::move(other.m_name)), m_capacity(std::exchange(other.m_capacity, 0)) {}

ExampleResource& ExampleResource::operator=(ExampleResource&& other) noexcept {
	if (this != &other) {
		m_name = std::move(other.m_name);
		m_capacity = std::exchange(other.m_capacity, 0);
	}
	return *this;
}

} // namespace advent::core
