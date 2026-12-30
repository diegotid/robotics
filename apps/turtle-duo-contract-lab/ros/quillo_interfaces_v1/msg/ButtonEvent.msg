# Proposed V1 contract; simulation only, not hardware release.
uint8 GREEN=0
uint8 PHYSICAL_ARM_STATUS=1
uint8 OFF_STATUS=2
uint8 PRESS=0
uint8 RELEASE=1
uint8 PARKED=0
uint8 MOVING=1
uint8 UNKNOWN=2
SampleMeta meta
uint8[16] event_id
uint8 button
uint8 edge
uint8 context
bool stop_requested
