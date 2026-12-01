#pragma once
#include <stdint.h>

#if defined(_WIN32)
#define RG_GUARD_API __declspec(dllexport)
#else
#define RG_GUARD_API
#endif

// Serialized dispatch by a single receiving thread. The transport maps the
// validated session to a generation and resolves peer identities itself.
enum rg_event_kind { RG_REGISTER = 1, RG_PROPOSE, RG_TIMER, RG_CANCEL, RG_DISCONNECT };
enum rg_status { RG_IGNORED, RG_REGISTERED, RG_APPROVED, RG_REJECTED, RG_STOP, RG_DEGRADED_APPROVED };
enum rg_reason { RG_OK, RG_TIMEOUT, RG_IDENTITY, RG_INVALID_OBS, RG_BOUNDS, RG_SLEW,
                 RG_UNAUTHORIZED, RG_CANCELED, RG_DISCONNECTED, RG_OVERLAP, RG_CLOCK, RG_POLICY_BUDGET };

struct rg_event {
    uint64_t generation, now_ns, peer;
    uint32_t seq, kind;
    double sim_time_s, pitch_rad, com_z_m, command;
    uint32_t valid;
};

struct rg_decision {
    uint64_t generation, received_ns, decided_ns;
    uint32_t seq, status, reason;
    double command;
};

struct rg_guard_state {
    uint64_t generation, timeout_ns, ingress_peer, policy_peer, received_ns;
    uint32_t seq, pending, stopped;
    double max_step, last_command, last_sim_time;
    uint64_t policy_budget_ns;
    uint32_t degraded_reason;
};

extern "C" {
RG_GUARD_API uint32_t rg_guard_size();
RG_GUARD_API int rg_guard_set_policy_budget(rg_guard_state*, uint64_t budget_ns);
// Zero-initialize before first reset. A reset requires a fresh, increasing
// generation and previously settled requests, including canceled requests.
RG_GUARD_API int rg_guard_reset(rg_guard_state*, uint64_t generation, uint64_t timeout_ns,
                                uint64_t ingress_peer, uint64_t policy_peer, double max_step);
RG_GUARD_API void rg_guard_dispatch(rg_guard_state*, const rg_event*, rg_decision*);
RG_GUARD_API int rg_guard_stopped(const rg_guard_state*);
}
