#pragma once
#include "counter.hpp"
#include <condition_variable>
#include <memory>
#include <mutex>
#include <stdexcept>

namespace quillo::hook::test_only {
// Scheduling controls belong to the fake dispatch envelope, NEVER the callback.
struct Pause {
  std::mutex mutex;
  std::condition_variable cv;
  bool entered = false, released = false;
  void arrive_and_wait() {
    std::unique_lock lock(mutex);
    entered = true;
    cv.notify_all();
    cv.wait(lock, [&] { return released; });
  }
  void wait_entered() {
    std::unique_lock lock(mutex);
    cv.wait(lock, [&] { return entered; });
  }
  void release() {
    std::lock_guard lock(mutex);
    released = true;
    cv.notify_all();
  }
};

// Simulated guarantees, not measurements of RMW:
// - all dispatch/set/clear/destroy operations share one slot mutex;
// - synchronous backlog callback during claim, serialized callback writers;
// - successful clear waits for dispatched calls and prevents later calls;
// - duplicate ownership is rejected before modification; clear cannot fail.
// No real subscription, ROS library, queue, messages or sample consumption.
class TestSubscription final {
  std::mutex slot_;
  Callback callback_ = nullptr;
  const void *data_ = nullptr;
  std::size_t backlog_;
  bool destroyed_ = false, ever_claimed_ = false;
 public:
  explicit TestSubscription(std::size_t backlog = 0) : backlog_(backlog) {}
  void claim(Callback cb, const void *data) {
    if (!cb || !data) throw std::invalid_argument("callback and state required");
    std::lock_guard lock(slot_);
    if (destroyed_ || ever_claimed_) throw std::logic_error("slot unavailable; no reattach");
    // No operation below this point throws; no ambiguous partial registration.
    if (backlog_) cb(data, backlog_);
    backlog_ = 0;
    callback_ = cb;
    data_ = data;
    ever_claimed_ = true;
  }
  void clear(Pause *before_lock = nullptr) {
    if (before_lock) before_lock->arrive_and_wait();
    std::lock_guard lock(slot_);
    callback_ = nullptr;
    data_ = nullptr;
  }
  bool emit(std::size_t events, Pause *before = nullptr, Pause *after = nullptr) {
    std::lock_guard lock(slot_);
    if (destroyed_) throw std::logic_error("subscription destroyed");
    if (!callback_) return false;
    if (before) before->arrive_and_wait();
    callback_(data_, events);
    if (after) after->arrive_and_wait();
    return true;
  }
  void destroy() {
    std::lock_guard lock(slot_);
    if (callback_) throw std::logic_error("explicit detach required before destruction");
    destroyed_ = true;
  }
};

class Observer final {
  std::shared_ptr<TestSubscription> owner_;
  // One fixed allocation; retained for stable snapshots until observer destruction.
  std::unique_ptr<State> state_ = std::make_unique<State>();
  enum Phase : unsigned { active, closing, closed };
  std::atomic<unsigned> phase_{active};
 public:
  explicit Observer(std::shared_ptr<TestSubscription> sub) : owner_(std::move(sub)) {
    if (!owner_) throw std::invalid_argument("typed test subscription required");
    owner_->claim(callback, state_.get());
    state_->attaching.store(0);
  }
  Observer(const Observer &) = delete;
  Observer &operator=(const Observer &) = delete;
  // Fake clear has no failure path. This fallback is not the explicit protocol.
  ~Observer() { if (phase_.load() != closed) close(); }
  void close(Pause *before_clear = nullptr) {
    unsigned expected = active;
    if (!phase_.compare_exchange_strong(expected, closing)) {
      if (expected == closed) return;
      throw std::logic_error("detach already in progress");
    }
    // No bridge mutex held; fake setter serializes and joins dispatches.
    owner_->clear(before_clear);
    phase_.store(closed);
  }
  Snapshot snapshot() const noexcept { return state_->snapshot(); }
  bool is_closed() const noexcept { return phase_.load() == closed; }
};
}  // namespace quillo::hook::test_only
