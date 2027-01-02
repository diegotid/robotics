// COMPILE ONLY. Never linked into the test module. No registration expression.
#include <rcl/subscription.h>
#include <rmw/rmw.h>
#include "counter.hpp"

using RclSetter = rcl_ret_t (*)(const rcl_subscription_t *, rcl_event_callback_t,
                               const void *);
using RmwSetter = rmw_ret_t (*)(rmw_subscription_t *, rmw_event_callback_t,
                               const void *);
static_assert(std::is_same_v<quillo::hook::Callback, rmw_event_callback_t>);
static_assert(std::is_same_v<rcl_event_callback_t, rmw_event_callback_t>);
// Typed constexpr arguments also check the setter signatures, without putting
// GCC's warn_unused_result function attribute into a template argument.
constexpr bool accepts_rcl(RclSetter) { return true; }
constexpr bool accepts_rmw(RmwSetter) { return true; }
static_assert(accepts_rcl(&rcl_subscription_set_on_new_message_callback));
static_assert(accepts_rmw(&rmw_subscription_set_on_new_message_callback));
static_assert(std::is_convertible_v<decltype(&quillo::hook::callback), rcl_event_callback_t>);
