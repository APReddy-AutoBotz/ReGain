// Host test boundary only. The executable guest ingress calls the C++ API.
#include "../qnx/observation_reader.h"

extern "C" int test_read_body(const char* body, size_t bytes, const char* session, uint32_t seq,
                              regain::qnx::GuestObservation* out) {
    return regain::qnx::read_observation_body(body, bytes, session, seq, *out);
}

extern "C" size_t test_guest_record_size() { return sizeof(regain::qnx::GuestObservation); }
