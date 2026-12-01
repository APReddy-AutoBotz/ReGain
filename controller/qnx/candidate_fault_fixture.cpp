// Acceptance only. The unmodified production policy still executes. Replace only its
// proposed value before the ordinary IPC message is sent to the independent supervisor.
#include "../core/policy.h"
#include <limits>

extern "C" int __real_regain_propose(PolicyState*, const WalkerSensors*, int, double,
                                     double, double, WalkerCandidate*);
extern "C" int __wrap_regain_propose(PolicyState* state, const WalkerSensors* sensors, int arm,
                                     double weight, double envelope, double period, WalkerCandidate* out) {
    const int ok = __real_regain_propose(state, sensors, arm, weight, envelope, period, out);
    if (!ok) return ok;
    switch (arm) {
        case Local: out->command = 0.51; break;
        case Mirror: out->command = -0.51; break;
        case Bilateral: out->command = std::numeric_limits<double>::quiet_NaN(); break;
        case BilateralAblation: out->command = 0.021; break;
        default: break;
    }
    return ok;
}
