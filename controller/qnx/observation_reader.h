#pragma once

#include <stddef.h>
#include <stdint.h>
#include "../core/policy.h"

namespace regain::qnx {

// Decoded process-local record. No pointers into the JSON input are retained.
struct GuestObservation {
    WalkerSensors sensors;
    uint32_t seq;
    double sim_time_s, com_z_m;
    char host_token[21];
    char session[65];
    bool right_resultant_available, left_resultant_available;
    double left_resultant_n;
    bool left_vector_available, right_vector_available;
    double left_force_xyz_n[3], right_force_xyz_n[3];
    double com_x_m, com_vz_m_s;
};

// Pass the body only, after bounding the four-byte frame prefix. On failure
// the output record is unchanged. The caller owns sequencing and STOP.
bool read_observation_body(const char* body, size_t bytes, const char* expected_session,
                           uint32_t expected_seq, GuestObservation& out);

}
