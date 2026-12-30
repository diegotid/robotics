# Proposed V1 contract; simulation only, not hardware release.
uint8 FORWARD_SEGMENT=0
uint8 TURN_IN_PLACE=1
uint8 kind
float32 distance_m
float32 angle_rad
float32 max_v_m_s
float32 max_omega_rad_s
uint32 max_duration_ms
uint32 required_modalities
string<=48 footprint_revision
