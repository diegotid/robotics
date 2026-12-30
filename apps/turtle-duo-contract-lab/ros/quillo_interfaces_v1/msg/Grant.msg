# Proposed V1 contract; simulation only, not hardware release.
MotionContext context
Primitive primitive
string<=48 policy_revision
string<=32 caregiver_key_id
uint64 issued_edge_steady_ns
uint64 admission_deadline_edge_ns
uint8[16] clock_map_id
uint8[16] grant_nonce
uint8[<=128] signature
