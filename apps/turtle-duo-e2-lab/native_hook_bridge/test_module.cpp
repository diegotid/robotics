// Test backend only. No ROS headers/libraries, dynamic loader or rclpy imports.
#include <pybind11/pybind11.h>
#include "test_backend.hpp"
#include <thread>
#include <vector>

namespace py = pybind11;
using namespace pybind11::literals;
namespace h = quillo::hook;
namespace t = h::test_only;

static std::uint64_t integer(const py::handle &value) {
  if (!PyLong_CheckExact(value.ptr())) throw py::type_error("exact nonnegative int required");
  auto n = PyLong_AsUnsignedLongLong(value.ptr());
  if (PyErr_Occurred()) throw py::error_already_set();
  return n;
}

static py::dict snapshot(const t::Observer &observer) {
  // Reading CLOSED first means a true result precedes all final counter loads.
  const bool closed = observer.is_closed();
  const auto s = observer.snapshot();
  return py::dict("calls"_a=s.calls, "events"_a=s.events,
                  "registration_overlap"_a=s.registration_overlap,
                  "overflow"_a=bool(s.flags & h::overflow),
                  "zero_events"_a=bool(s.flags & h::zero_events),
                  "complete"_a=s.complete(), "closed"_a=closed);
}

PYBIND11_MODULE(_quillo_hook_test, module) {
  // Import defines types and constants only. It creates no backend or observer.
  module.attr("BACKEND") = "test-only";
  module.attr("REAL_REGISTRATION_AVAILABLE") = false;
  module.attr("STATE_BYTES") = sizeof(h::State);
  py::class_<t::TestSubscription, std::shared_ptr<t::TestSubscription>>(module, "TestSubscription")
      .def("destroy", &t::TestSubscription::destroy, py::call_guard<py::gil_scoped_release>())
      .def("emit_native", [](const std::shared_ptr<t::TestSubscription> &sub,
                            py::object events, py::object repetitions, py::object workers) {
        const auto n = integer(events), count = integer(repetitions), threads = integer(workers);
        if (count < 1 || count > 10000 || threads < 1 || threads > 8)
          throw py::value_error("repetitions 1..10000, workers 1..8 required");
        std::atomic<std::uint64_t> delivered{0};
        std::exception_ptr failure;
        std::mutex failure_mutex;
        // Deliberately keep the GIL throughout native thread launch and join.
        // A callback that needed Python/GIL would deadlock this bounded test.
        const auto emit = [&] {
          try {
            for (std::uint64_t i = 0; i < count; ++i) if (sub->emit(n)) ++delivered;
          } catch (...) {
            std::lock_guard lock(failure_mutex);
            failure = std::current_exception();
          }
        };
        std::vector<std::thread> pool;
        pool.reserve(threads);
        try {
          for (std::uint64_t i = 0; i < threads; ++i) pool.emplace_back(emit);
        } catch (...) {
          for (auto &thread : pool) thread.join();
          throw;
        }
        for (auto &thread : pool) thread.join();
        if (failure) std::rethrow_exception(failure);
        return delivered.load();
      }, py::arg("events"), py::arg("repetitions")=1, py::arg("workers")=1);
  py::class_<t::Observer, std::shared_ptr<t::Observer>>(module, "Observer")
      .def("snapshot", &snapshot)
      .def("detach", [](t::Observer &o) { o.close(); }, py::call_guard<py::gil_scoped_release>())
      .def("close", [](t::Observer &o) { o.close(); }, py::call_guard<py::gil_scoped_release>())
      .def("__enter__", [](std::shared_ptr<t::Observer> self) {
        if (self->is_closed()) throw std::logic_error("observer closed");
        return self;
      })
      .def("__exit__", [](t::Observer &o, py::object, py::object, py::object) {
        py::gil_scoped_release release;
        o.close();
      });
  module.def("create_test_subscription", [](const std::string &backend, py::object backlog) {
    if (backend != "test-only") throw py::value_error("only explicit test-only backend exists");
    return std::make_shared<t::TestSubscription>(integer(backlog));
  }, py::kw_only(), py::arg("backend"), py::arg("backlog")=0);
  module.def("attach", [](std::shared_ptr<t::TestSubscription> sub) {
    py::gil_scoped_release release;
    return std::make_shared<t::Observer>(std::move(sub));
  }, py::arg("subscription").none(false));
}
