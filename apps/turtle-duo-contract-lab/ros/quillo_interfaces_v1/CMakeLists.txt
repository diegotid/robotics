cmake_minimum_required(VERSION 3.8)
project(quillo_interfaces_v1)
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(action_msgs REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME}
  "action/ExecutePrimitive.action"
  "msg/ButtonEvent.msg"
  "msg/Grant.msg"
  "msg/MotionContext.msg"
  "msg/MotionPermit.msg"
  "msg/MotionProposal.msg"
  "msg/MotionStatus.msg"
  "msg/Primitive.msg"
  "msg/RangeReading.msg"
  "msg/RangeSet.msg"
  "msg/Reason.msg"
  "msg/SafetyEvent.msg"
  "msg/SafetyMode.msg"
  "msg/SafetyState.msg"
  "msg/SampleMeta.msg"
  "msg/StopRequest.msg"
  "msg/TimedEnvelope.msg"
  "msg/WheelFeedback.msg"
  "srv/ClockExchange.srv"
  "srv/PairSession.srv"
  "srv/AuthenticatedClockExchange.srv"
  "srv/GetCapabilities.srv"
  "srv/GetMotionState.srv"
  "srv/RequestStop.srv"
  DEPENDENCIES action_msgs
)
ament_export_dependencies(rosidl_default_runtime)
ament_package()
