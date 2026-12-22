#pragma once

#include <cstdint>
#include <string>
#include <string_view>

namespace advent::core {

/// @brief Example public engine class owning a resource via RAII.
/// @ingroup Core
class ExampleResource {
public:
	/// @brief Creates an empty ExampleResource.
	ExampleResource() noexcept = default;

	/// @brief Creates a named ExampleResource with an initial capacity.
	/// @param name Human-readable resource identifier.
	/// @param capacity Number of elements to reserve.
	explicit ExampleResource(std::string_view name, std::uint32_t capacity);

	/// @brief Releases owned resources.
	~ExampleResource() noexcept;

	ExampleResource(const ExampleResource&) = delete;
	ExampleResource& operator=(const ExampleResource&) = delete;

	/// @brief Transfers ownership from another instance.
	/// @param other Source resource left in a valid empty state.
	ExampleResource(ExampleResource&& other) noexcept;

	/// @brief Transfers ownership by move assignment.
	/// @param other Source resource left in a valid empty state.
	/// @return Reference to this instance.
	ExampleResource& operator=(ExampleResource&& other) noexcept;

	/// @brief Returns the configured resource name.
	/// @return Non-owning view into the stored name.
	[[nodiscard]] std::string_view name() const noexcept { return m_name; }

	/// @brief Returns the configured capacity.
	/// @return Capacity in elements.
	[[nodiscard]] std::uint32_t capacity() const noexcept { return m_capacity; }

	/// @brief Checks whether the resource has been initialized.
	/// @return True if capacity is non-zero.
	[[nodiscard]] bool isValid() const noexcept { return m_capacity > 0; }

private:
	std::string m_name;
	std::uint32_t m_capacity = 0;
};

} // namespace advent::core
