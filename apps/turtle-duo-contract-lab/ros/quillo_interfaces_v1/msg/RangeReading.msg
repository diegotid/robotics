# Proposed V1 contract; simulation only, not hardware release.
uint8 FRONT_CENTER=0
uint8 FRONT_LEFT=1
uint8 FRONT_RIGHT=2
uint8 REAR=3
uint8 UNKNOWN=0
uint8 VALID=1
uint8 NO_ECHO=2
uint8 OUT_OF_RANGE=3
uint8 FAULT=4
uint8 STALE=5
uint8 zone
uint8 validity
float32 range_m
uint64 sampled_mcu_tick_us
uint16 receiver_age_upper_ms
float32 min_m
float32 max_m
