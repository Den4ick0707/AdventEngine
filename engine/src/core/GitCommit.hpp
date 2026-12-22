#pragma once

#include <string_view>

namespace advent::core::detail {

[[nodiscard]] std::string_view gitCommit() noexcept;

} // namespace advent::core::detail
