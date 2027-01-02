#include "test_backend.hpp"
#include <cassert>
#include <iostream>
#include <thread>
#include <vector>

namespace h = quillo::hook;
namespace t = h::test_only;
template <typename F> void rejects(F operation) {
  bool rejected = false;
  try { operation(); } catch (const std::logic_error &) { rejected = true; }
  assert(rejected);
}

static void counters() {
  h::State state;
  h::callback(&state, 7);
  assert(state.snapshot().registration_overlap == 1);
  state.attaching.store(0);
  constexpr auto max = UINT64_MAX;
  state.calls.store(max - 1);
  state.events.store(max - 1);
  h::callback(&state, 1);
  assert(state.snapshot().flags == 0);  // exact capacity is still complete
  h::callback(&state, 1);
  auto final = state.snapshot();
  assert(final.calls == max && final.events == max && (final.flags & h::overflow));
  h::callback(&state, 0);
  assert(state.snapshot().flags == (h::overflow | h::zero_events));
  h::State overlap;
  overlap.overlap.store(max);
  h::callback(&overlap, 1);
  assert(overlap.snapshot().registration_overlap == max);
  assert(overlap.snapshot().flags == h::overflow);
}

static void lifecycle() {
  rejects([] { t::Observer bad(nullptr); });
  auto sub = std::make_shared<t::TestSubscription>(13);
  auto observer = std::make_unique<t::Observer>(sub);
  assert(observer->snapshot().events == 13);
  assert(observer->snapshot().registration_overlap == 1);
  rejects([&] { t::Observer duplicate(sub); });
  rejects([&] { sub->claim(nullptr, nullptr); });
  rejects([&] { sub->destroy(); });
  observer->close();
  observer->close();
  assert(!sub->emit(5));
  assert(observer->snapshot().events == 13);
  observer.reset();  // state actually freed before attempted late dispatch
  assert(!sub->emit(5));
  rejects([&] { t::Observer reattach(sub); });
  sub->destroy();
  sub->destroy();
  rejects([&] { sub->emit(5); });
  rejects([&] { t::Observer stale(sub); });
  auto retained = std::make_shared<t::TestSubscription>();
  std::weak_ptr<t::TestSubscription> weak = retained;
  auto owner = std::make_unique<t::Observer>(retained);
  retained.reset();
  assert(!weak.expired());
  owner->close();
  owner.reset();
  assert(weak.expired());
}

static void concurrency() {
  auto sub = std::make_shared<t::TestSubscription>();
  t::Observer observer(sub);
  std::atomic<bool> done{false};
  t::Pause reader_started;
  std::thread reader([&] {
    std::uint64_t calls = 0, events = 0;
    reader_started.arrive_and_wait();
    while (!done.load()) {
      const auto s = observer.snapshot();
      assert(s.calls >= calls && s.events >= events && s.flags == 0);
      calls = s.calls; events = s.events;
      // No cross-field equality assertion for non-transactional snapshots.
    }
  });
  reader_started.wait_entered();
  reader_started.release();
  std::vector<std::thread> writers;
  for (int i = 0; i < 4; ++i) writers.emplace_back([&] {
    for (int j = 0; j < 500; ++j) assert(sub->emit(3));
  });
  for (auto &writer : writers) writer.join();
  done.store(true);
  reader.join();
  observer.close();
  assert(observer.snapshot().calls == 2000 && observer.snapshot().events == 6000);
}

static void withdrawal(bool after_callback) {
  auto sub = std::make_shared<t::TestSubscription>();
  auto observer = std::make_unique<t::Observer>(sub);
  t::Pause dispatch, clear;
  std::atomic<bool> closed{false};
  std::thread receiver([&] {
    assert(sub->emit(9, after_callback ? nullptr : &dispatch,
                       after_callback ? &dispatch : nullptr));
  });
  dispatch.wait_entered();  // slot selected/locked, optionally callback already returned
  std::thread closer([&] { observer->close(&clear); closed.store(true); });
  clear.wait_entered();    // phase is CLOSING, setter about to acquire backend lock
  rejects([&] { observer->close(); });  // simultaneous close explicitly rejected
  assert(!closed.load());
  assert(observer->snapshot().events == (after_callback ? 9 : 0));
  clear.release();
  assert(!closed.load());  // receiver still owns dispatch envelope
  dispatch.release();
  receiver.join(); closer.join();
  assert(closed.load() && observer->is_closed());
  assert(observer->snapshot().calls == 1 && observer->snapshot().events == 9);
  observer.reset();
  assert(!sub->emit(1));  // stale dispatch after state destruction cannot call it
  sub->destroy();
}

int main() {
  counters(); lifecycle(); concurrency(); withdrawal(false); withdrawal(true);
  std::cout << "PASS: 5 native groups; state_bytes=" << sizeof(h::State) << '\n';
}
