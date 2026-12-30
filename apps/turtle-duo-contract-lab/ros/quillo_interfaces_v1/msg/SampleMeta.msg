# Proposed V1 contract; simulation only, not hardware release.
uint16 schema_minor
uint8[16] source_boot
uint64 stream_seq
uint64 capture_steady_ns
uint32 valid_for_ms
uint8[16] clock_map_id
uint8[16] trace_id
bool capture_valid
