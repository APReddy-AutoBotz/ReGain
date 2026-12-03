// Browser-only adapter. The simulator supplies observations at each control interval.
#include "../../controller/core/policy.h"
#include "../../controller/supervision/guard.h"

namespace {
struct Pair {
    WalkerSensors sensors{};
    PolicyState policies[2]{};
    rg_guard_state guards[2]{};
    rg_decision decisions[2]{};
};
Pair pair{};
}

extern "C" {
void reset_pair() {
    pair = {};
    for (int side = 0; side < 2; ++side) {
        rg_guard_reset(&pair.guards[side], 1, 250000000, 1, 2 + side, 0.02);
        rg_guard_set_policy_budget(&pair.guards[side], 50000000);
    }
}

void observe(double left_n, double right_n, double right_resultant, double left_angle,
             double right_angle, double left_vel, double right_vel, double pitch,
             double pitch_rate, double com_vx, int left_contact, int right_contact) {
    pair.sensors = {left_n, right_n, right_resultant, left_angle, right_angle, left_vel,
                    right_vel, pitch, pitch_rate, com_vx, left_contact, right_contact};
}

// Each dispatch is synchronous in this browser experiment. No guest timing is measured.
int decide(int side, int arm, unsigned seq, bool disconnect, double time, double com_z,
           double left_resultant, double weight) {
    if (side < 0 || side > 1) return RG_STOP;
    auto& guard = pair.guards[side];
    auto& decision = pair.decisions[side];
    rg_event event{};
    event.generation = 1;
    event.seq = seq;
    event.now_ns = static_cast<uint64_t>(seq) * 10000000;
    event.sim_time_s = time;
    event.pitch_rad = pair.sensors.pitch_rad;
    event.com_z_m = com_z;
    event.valid = 1;
    if (disconnect) {
        event.kind = RG_DISCONNECT;
        event.peer = 2 + side;
        rg_guard_dispatch(&guard, &event, &decision);
    }
    event.kind = RG_REGISTER;
    event.peer = 1;
    rg_guard_dispatch(&guard, &event, &decision);
    if (decision.status == RG_REGISTERED) {
        WalkerCandidate proposal{};
        if (!regain_propose_side(&pair.policies[side], &pair.sensors, side, left_resultant,
                                 arm, weight, 0.8, 0.01, &proposal)) return RG_STOP;
        event.kind = RG_PROPOSE;
        event.peer = 2 + side;
        event.command = proposal.command;
        rg_guard_dispatch(&guard, &event, &decision);
    }
    return decision.status;
}
double command(int side) { return pair.decisions[side].command; }
}
