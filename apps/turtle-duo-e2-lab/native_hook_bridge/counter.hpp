#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <type_traits>

namespace quillo::hook {
using Callback = void (*)(const void *, std::size_t);
static_assert(sizeof(std::size_t) == sizeof(std::uint64_t), "64-bit size_t required");
static_assert(std::atomic<std::uint64_t>::is_always_lock_free,
              "No fallback to locking atomics is permitted");

enum Flag : std::uint64_t { overflow = 1, zero_events = 2 };
struct Snapshot {
  std::uint64_t calls, events, registration_overlap, flags;
  bool complete() const noexcept { return flags == 0; }
};

// Exactly one serialized callback writer; readers never reset counters.
// Mutable atomics allow the API's const user_data without casting away const.
struct State final {
  mutable std::atomic<std::uint64_t> calls{0}, events{0}, overlap{0}, flags{0};
  std::atomic<std::uint64_t> attaching{1};

  Snapshot snapshot() const noexcept {
    // Individually atomic, NOT a transactional tuple during reception.
    return {calls.load(), events.load(), overlap.load(), flags.load()};
  }
};
static_assert(sizeof(State) <= 256, "Fixed per-subscription counter allocation cap");

inline void add(std::atomic<std::uint64_t> &counter, std::uint64_t n,
                const State &state) noexcept {
  const auto old = counter.load();
  constexpr auto max = std::numeric_limits<std::uint64_t>::max();
  if (n > max - old) {
    counter.store(max);
    state.flags.store(state.flags.load() | overflow);
  } else {
    counter.store(old + n);
  }
}

// Receiver path: no GIL/Python, locks, clocks, wakeups, I/O, allocation or loops.
// Precondition: non-null state remains alive until successful setter quiescence.
inline void callback(const void *user_data, std::size_t count) noexcept {
  const auto &state = *static_cast<const State *>(user_data);
  add(state.calls, 1, state);
  add(state.events, count, state);
  if (state.attaching.load()) add(state.overlap, 1, state);
  if (count == 0) state.flags.store(state.flags.load() | zero_events);
}
static_assert(std::is_convertible_v<decltype(&callback), Callback>);
}  // namespace quillo::hook
