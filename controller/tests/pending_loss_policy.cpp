// Fault policy linked only into the disposable G2 application test executable.
#include "../core/policy.h"

#include <chrono>
#include <csignal>
#include <cstdio>
#include <thread>
#include <unistd.h>

namespace {
// Initialized before main forks ingress and the policy. Only this test launcher
// may be signalled by its own policy child.
const pid_t launcher = getpid();
}

extern "C" int __wrap_regain_propose(PolicyState*, const WalkerSensors*, int arm,
                                     double, double, double, WalkerCandidate*) {
    if (launcher <= 1 || getppid() != launcher) return 0;
    const char* fault = arm == Local ? "policy-exit" :
                        arm == Mirror ? "supervisor-exit" :
                        arm == Bilateral ? "policy-hang" : nullptr;
    if (!fault) return 0;
    // Dispatch releases the observation only after the production supervisor
    // confirms the corresponding registration.
    std::fprintf(stderr, "registered_work_fault=%s policy_pid=%d supervisor_pid=%d\n",
                 fault, static_cast<int>(getpid()), static_cast<int>(launcher));
    std::fflush(stderr);
    if (arm == Local) _exit(73);
    if (arm == Mirror) {
        if (getppid() != launcher || kill(launcher, SIGTERM) != 0) _exit(74);
        _exit(75);
    }
    std::this_thread::sleep_for(std::chrono::milliseconds(750));
    return 0;
}
