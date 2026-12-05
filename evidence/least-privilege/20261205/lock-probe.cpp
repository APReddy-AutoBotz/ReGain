#include "controller/qnx/policy_abilities.h"
#include <sys/neutrino.h>
#include <sys/wait.h>

int main() {
    constexpr unsigned domains = PROCMGR_ADN_ROOT | PROCMGR_ADN_NONROOT;
    int channel = ChannelCreate(0);
    if (channel == -1 || ChannelDestroy(channel) == -1) return 2;
    std::printf("uid=%d public channel before lockdown=allowed\n", int(geteuid()));
    std::fflush(stdout);
    // Keep the existing public-channel setting, lock it on this test process,
    // then fork to exercise an inherited lock without modifying the controller.
    pid_t fixture = fork();
    if (!fixture) {
        int rc = procmgr_ability(0, domains | PROCMGR_AOP_LOCK | PROCMGR_AID_PUBLIC_CHANNEL, PROCMGR_AID_EOL);
        if (rc) _exit(3);
        pid_t child = fork();
        if (!child) {
            regain::qnx::restrict_policy_abilities();
            _exit(4);
        }
        int status = 0;
        if (child == -1 || waitpid(child, &status, 0) != child || !WIFEXITED(status)) _exit(5);
        std::fprintf(stderr, "inherited locked grant: child exit=%d\n", WEXITSTATUS(status));
        _exit(WEXITSTATUS(status) == EXIT_FAILURE ? 0 : 6);
    }
    int status = 0;
    if (fixture == -1 || waitpid(fixture, &status, 0) != fixture || !WIFEXITED(status) || WEXITSTATUS(status)) return 7;
    regain::qnx::restrict_policy_abilities();
    int rc = procmgr_ability(0, domains | PROCMGR_AOP_ALLOW | PROCMGR_AID_PUBLIC_CHANNEL, PROCMGR_AID_EOL);
    channel = ChannelCreate(0);
    int denied = channel == -1 ? errno : 0;
    std::printf("request public_channel after lockdown=%d public ChannelCreate errno=%d\n", rc, denied);
    if (denied != EPERM) return 8;
    regain::qnx::restrict_policy_abilities();
    return 0;
}
