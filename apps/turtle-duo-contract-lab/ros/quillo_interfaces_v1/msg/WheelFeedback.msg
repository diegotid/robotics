# Proposed V1 contract; simulation only, not hardware release.
SampleMeta meta
int64 left_ticks
int64 right_ticks
float32 left_speed_m_s
float32 right_speed_m_s
uint8 valid_mask
uint8 direction_known_mask
uint16 feedback_age_ms
bool no_progress
uint8 current_valid_mask
float32 left_current_a
float32 right_current_a
