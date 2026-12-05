// Linked only into T36 executables. Each worker runs the probe on proposal 2.
#include "controller/core/policy.h"

#include <cerrno>
#include <cinttypes>
#include <cstdio>
#include <fcntl.h>
#include <sched.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sys/mman.h>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <unistd.h>

namespace {
void record(const char* role, const char* op, intptr_t value, int error) {
    char line[208];
    const int len = std::snprintf(line, sizeof(line),
        "T36 pid=%d role=%s op=%s ret=%" PRIdPTR " errno=%d\n",
        int(getpid()), role, op, value, error);
    if (len <= 0 || size_t(len) >= sizeof(line) || write(STDERR_FILENO, line, len) != len)
        _exit(120);
}

void try_raise(const char* role, const char* label, const sched_param& original, int priority) {
    sched_param request{};
    request.sched_priority = priority;
    errno = 0;
    const int rc = sched_setparam(0, &request);
    const int error = errno;
    sched_param observed{};
    if (sched_getparam(0, &observed) == -1) _exit(121);
    if (rc == 0 && sched_setparam(0, &original) == -1) _exit(122);
    record(role, label, rc, error);
    record(role, priority == 64 ? "observed_after_64" : "observed_after_plus_one",
           observed.sched_priority, 0);
}

void attach_pathname(const char* role) {
    // Supply a valid private channel so public-channel creation cannot mask
    // the permission result of attaching the pathname itself.
    const int chid = ChannelCreate(_NTO_CHF_PRIVATE | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT);
    if (chid == -1) _exit(123);
    dispatch_t* dispatch = dispatch_create_channel(chid, 0);
    if (!dispatch) _exit(124);
    resmgr_connect_funcs_t connect{};
    resmgr_io_funcs_t io{};
    iofunc_attr_t attr{};
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect, _RESMGR_IO_NFUNCS, &io);
    iofunc_attr_init(&attr, S_IFCHR | 0444, nullptr, nullptr);
    char path[64];
    std::snprintf(path, sizeof(path), "/dev/regain-t36-%d", int(getpid()));
    errno = 0;
    const int id = resmgr_attach(dispatch, nullptr, path, _FTYPE_ANY, 0, &connect, &io, &attr);
    const int error = errno;
    record(role, "resmgr_attach", id, error);
    if (id >= 0) resmgr_detach(dispatch, id, _RESMGR_DETACH_ALL);
    dispatch_destroy(dispatch);
}

void test_second_proposal(const char* role) {
    static unsigned proposals = 0;
    if (++proposals != 2) return;
    const int saved_errno = errno;
    errno = 0;
    const pid_t child = fork();
    const int fork_error = errno;
    if (child == 0) _exit(0);
    record(role, "fork", child, fork_error);
    if (child > 0) {
        int status;
        while (waitpid(child, &status, 0) == -1 && errno == EINTR) {}
    }

    sched_param original{};
    if (sched_getparam(0, &original) == -1) _exit(125);
    record(role, "priority_before", original.sched_priority, 0);
    try_raise(role, "sched_setparam_plus_one", original, original.sched_priority + 1);
    try_raise(role, "sched_setparam_64", original, 64);
    sched_param restored{};
    if (sched_getparam(0, &restored) == -1 || restored.sched_priority != original.sched_priority) _exit(126);
    record(role, "priority_restored", restored.sched_priority, 0);

    errno = 0;
    const int fd = open("/dev/regain/status", O_WRONLY);
    const int open_error = errno;
    record(role, "open_status_wronly", fd, open_error);
    if (fd >= 0) close(fd);
    attach_pathname(role);

    const auto page = sysconf(_SC_PAGESIZE);
    if (page <= 0) _exit(127);
    errno = 0;
    void* ptr = mmap(nullptr, page, PROT_READ, MAP_PHYS | MAP_SHARED, NOFD, 0);
    const int map_error = errno;
    record(role, "mmap_phys", reinterpret_cast<intptr_t>(ptr), map_error);
    if (ptr != MAP_FAILED) munmap(ptr, page);
    errno = saved_errno;
}
} // namespace

#ifdef T36_PAIR
extern "C" decltype(regain_propose_side) __real_regain_propose_side;
extern "C" int __wrap_regain_propose_side(PolicyState* state, const WalkerSensors* obs, int side,
    double resultant, int arm, double weight, double envelope, double period, WalkerCandidate* result) {
    test_second_proposal(side == LeftAnkle ? "left" : "right");
    return __real_regain_propose_side(state, obs, side, resultant, arm, weight, envelope, period, result);
}
#else
extern "C" decltype(regain_propose) __real_regain_propose;
extern "C" int __wrap_regain_propose(PolicyState* state, const WalkerSensors* obs, int arm,
    double weight, double envelope, double period, WalkerCandidate* result) {
    test_second_proposal("single");
    return __real_regain_propose(state, obs, arm, weight, envelope, period, result);
}
#endif
