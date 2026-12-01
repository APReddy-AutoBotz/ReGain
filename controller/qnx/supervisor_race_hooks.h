#pragma once
// Linked only by the race fixture. These callbacks observe application API
// boundaries and coordinate disposable peers in selected deterministic cases.
#include <cstdint>

namespace regain::qnx::race {
void before_arm(uint32_t seq, uint64_t deadline_ns, int tid);
void timer_received(uint32_t pending_seq, uint64_t now_ns);
void before_terminal(int& chid, uint32_t seq, uint32_t status, uint32_t reason);
void after_terminal(uint32_t seq, int reply_error);
}
