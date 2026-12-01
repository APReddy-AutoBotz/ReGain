#include "guard.h"
#include <float.h>

namespace {
constexpr double max_command = 0.5;
constexpr double slew_roundoff = 1e-12;
constexpr uint32_t max_seq = 2147483647;

bool in_range(double x, double lo, double hi) {
    return x >= lo && x <= hi;
}

void finish(rg_guard_state& s, rg_decision& d, uint32_t status, uint32_t reason,
            uint64_t now, double command = 0.0) {
    d.generation = s.generation;
    d.seq = s.seq;
    d.received_ns = s.received_ns;
    d.decided_ns = now;
    d.status = status;
    d.reason = reason;
    d.command = command;
    s.pending = 0;
    if (status == RG_APPROVED || status == RG_DEGRADED_APPROVED) {
        s.last_command = command;
        ++s.seq;
    } else {
        s.stopped = 1;
    }
}

void degrade(rg_guard_state& s, rg_decision& d, uint32_t reason, uint64_t now) {
    if (!s.degraded_reason) s.degraded_reason = reason;
    if (!s.pending) return;
    const double old = s.last_command;
    const double next = old > s.max_step ? old - s.max_step : old < -s.max_step ? old + s.max_step : 0.0;
    finish(s, d, RG_DEGRADED_APPROVED, s.degraded_reason, now, next);
}
}

extern "C" uint32_t rg_guard_size() { return sizeof(rg_guard_state); }
extern "C" int rg_guard_set_policy_budget(rg_guard_state* s, uint64_t budget) {
    if (!s->generation || s->pending || s->stopped || s->seq != 1 || s->last_sim_time >= 0 ||
        s->policy_budget_ns || !budget || budget >= s->timeout_ns) return 0;
    s->policy_budget_ns = budget;
    return 1;
}
extern "C" int rg_guard_stopped(const rg_guard_state* s) { return !s->generation || s->stopped; }

extern "C" int rg_guard_reset(rg_guard_state* s, uint64_t gen, uint64_t timeout,
                              uint64_t ingress, uint64_t policy, double max_step) {
    if (s->pending || gen <= s->generation || !timeout || !ingress || !policy ||
        ingress == policy || !in_range(max_step, 0.0, 1.0) || max_step == 0.0)
        return 0;
    s->generation = gen;
    s->timeout_ns = timeout;
    s->ingress_peer = ingress;
    s->policy_peer = policy;
    s->received_ns = 0;
    s->seq = 1;
    s->pending = 0;
    s->stopped = 0;
    s->max_step = max_step;
    s->last_command = 0.0;
    s->last_sim_time = -1.0;
    s->policy_budget_ns = 0;
    s->degraded_reason = 0;
    return 1;
}

extern "C" void rg_guard_dispatch(rg_guard_state* state, const rg_event* event, rg_decision* decision) {
    rg_guard_state& s = *state;
    const rg_event& e = *event;
    rg_decision& d = *decision;
    d.status = RG_IGNORED;
    d.reason = RG_OK;
    if (rg_guard_stopped(&s)) return;
    // Recheck the deadline even when a timer pulse was delayed or lost.
    if (s.pending && (e.now_ns < s.received_ns || e.now_ns - s.received_ns >= s.timeout_ns)) {
        finish(s, d, RG_STOP, e.now_ns < s.received_ns ? RG_CLOCK : RG_TIMEOUT, e.now_ns);
        return;
    }
    if (e.generation != s.generation) return;
    if (e.kind == RG_DISCONNECT) {
        if (e.peer != s.ingress_peer && e.peer != s.policy_peer) return;
        if (e.peer == s.policy_peer && s.policy_budget_ns) {
            degrade(s, d, RG_DISCONNECTED, e.now_ns);
            return;
        }
        if (s.pending) finish(s, d, RG_STOP, RG_DISCONNECTED, e.now_ns);
        s.stopped = 1;
        return;
    }
    if (e.kind == RG_REGISTER) {
        if (e.peer != s.ingress_peer) return;
        if (s.pending) {
            finish(s, d, RG_STOP, RG_OVERLAP, e.now_ns);
            return;
        }
        // Invalid input before registration is a failed ingress operation; it
        // never opens a pending policy request.
        s.received_ns = e.now_ns;
        if (e.seq != s.seq || e.seq > max_seq) {
            finish(s, d, RG_STOP, RG_IDENTITY, e.now_ns);
            return;
        }
        if (e.valid != 1 || !(e.sim_time_s > s.last_sim_time) ||
            !in_range(e.sim_time_s, 0.0, DBL_MAX) ||
            !in_range(e.pitch_rad, -0.60, 0.60) || !in_range(e.com_z_m, 0.55, DBL_MAX)) {
            finish(s, d, RG_STOP, RG_INVALID_OBS, e.now_ns);
            return;
        }
        s.last_sim_time = e.sim_time_s;
        s.pending = 1;
        if (s.degraded_reason) {
            degrade(s, d, s.degraded_reason, e.now_ns);
            return;
        }
        d.status = RG_REGISTERED;
        return;
    }
    if (!s.pending || e.seq != s.seq) return;
    if (e.kind == RG_CANCEL && e.peer == s.ingress_peer) {
        finish(s, d, RG_STOP, RG_CANCELED, e.now_ns);
        return;
    }
    if (s.policy_budget_ns && (e.kind == RG_TIMER || (e.kind == RG_PROPOSE && e.peer == s.policy_peer))
        && e.now_ns - s.received_ns >= s.policy_budget_ns) {
        degrade(s, d, RG_POLICY_BUDGET, e.now_ns);
        return;
    }
    if (e.kind != RG_PROPOSE) return;
    if (e.peer != s.policy_peer) {
        finish(s, d, RG_REJECTED, RG_UNAUTHORIZED, e.now_ns);
    } else if (!in_range(e.command, -max_command, max_command)) {
        if (s.policy_budget_ns) degrade(s, d, RG_BOUNDS, e.now_ns);
        else finish(s, d, RG_REJECTED, RG_BOUNDS, e.now_ns);
    } else if (!in_range(e.command - s.last_command, -s.max_step - slew_roundoff, s.max_step + slew_roundoff)) {
        if (s.policy_budget_ns) degrade(s, d, RG_SLEW, e.now_ns);
        else finish(s, d, RG_REJECTED, RG_SLEW, e.now_ns);
    } else {
        finish(s, d, RG_APPROVED, RG_OK, e.now_ns, e.command);
    }
}
