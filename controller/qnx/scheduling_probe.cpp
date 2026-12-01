// Bounded QNX scheduling comparison against the unchanged production supervisor.
#include "supervisor_service.h"
#include "../supervision/guard.h"
#include <sys/mman.h>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <pthread.h>
#include <poll.h>
#include <signal.h>
#include <unistd.h>

#include <algorithm>
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <inttypes.h>
#include <new>

namespace {
using namespace regain::qnx;
constexpr uint64_t ms = 1000000, watchdog = 250 * ms, client_limit = 1500 * ms;
static_assert(std::atomic<uint64_t>::is_always_lock_free);

uint64_t clock_ns(clockid_t clock) {
    timespec t{};
    if (clock_gettime(clock, &t)) _exit(80);
    return uint64_t(t.tv_sec) * 1000000000 + uint64_t(t.tv_nsec);
}

struct Role { int policy = -1, requested = -1, assigned = -1, effective = -1, error = 0; unsigned mask = 0; };

bool configure(Role& role, int priority, int policy) {
    role.requested = priority;
    unsigned mask = 1;
    if (ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET, &mask) == -1 ||
        ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET, &role.mask) == -1) {
        role.error = errno;
        return false;
    }
    sched_param p{};
    p.sched_priority = priority;
    role.error = pthread_setschedparam(pthread_self(), policy, &p);
    if (!role.error) role.error = pthread_getschedparam(pthread_self(), &role.policy, &p);
    role.assigned = p.sched_priority;
    role.effective = p.sched_curpriority;
    return !role.error && role.mask == 1 && role.policy == policy &&
           role.assigned == priority && role.effective == priority;
}

struct Case { bool load, fixed, high, hang; int launch, rep; };
struct Shared {
    Role supervisor, ingress, collector, policy, burner;
    std::atomic<uint64_t> burner_cpu{0};
    std::atomic<bool> stop_burner{false};
    uint64_t before_ns = 0, after_ns = 0, overlap_cpu = 0, burner_total_cpu = 0, burner_wall = 0;
    uint32_t checksum = 0;
    int dispatch = -1, proposal_ack = -1, terminal_level = -1;
    uint32_t status = 0, reason = 0;
    double control = 0;
    uint64_t received = 0, decided = 0;
    int service_error = -1;
};
int ingress_level(const Case& c) { return c.launch - (c.high ? 0 : 3); }
int policy_level(const Case& c) { return ingress_level(c) - 1; }

bool put(int fd, char value) { return write(fd, &value, 1) == 1; }
bool take(int fd, char expected) {
    pollfd f{fd, POLLIN, 0};
    char actual{};
    return poll(&f, 1, 1800) == 1 && read(fd, &actual, 1) == 1 && actual == expected;
}
struct Pipes { int policy_ready[2], dispatch[2], finished[2]; };
Request message(Operation operation, uint32_t seq) {
    Request req{};
    req.version = regain::qnx::local_abi_version; req.bytes = sizeof(req); req.generation = 1;
    req.operation = operation; req.seq = seq;
    return req;
}
int send(int coid, const Request& req, Reply& r) {
    if (TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, nullptr, &client_limit, nullptr) < 0 ||
        MsgSend(coid, &req, sizeof(req), &r, sizeof(r)) < 0) return errno;
    return r.version == regain::qnx::local_abi_version && r.bytes == sizeof(r) && r.generation == 1 && r.seq == req.seq ? 0 : EPROTO;
}
int bind_to(pid_t pid, int chid) {
    const int coid = ConnectAttach(0, pid, chid, _NTO_SIDE_CHANNEL, 0);
    Reply ack{};
    return coid >= 0 && !send(coid, message(Operation::bind, 0), ack) && ack.status == RG_IGNORED ? coid : -1;
}

int burner(Shared& sh, const Case& c) {
    if (!configure(sh.burner, c.launch - 2, SCHED_RR)) return 1;
    const uint64_t start = clock_ns(CLOCK_MONOTONIC), cpu_start = clock_ns(CLOCK_THREAD_CPUTIME_ID);
    uint32_t value = 1;
    do {
        const uint64_t burst_end = clock_ns(CLOCK_MONOTONIC) + 6 * ms;
        do {
            for (unsigned i = 0; i < 1024; ++i) value = value * 1664525u + 1013904223u;
            sh.burner_cpu.store(clock_ns(CLOCK_THREAD_CPUTIME_ID), std::memory_order_release);
        } while (clock_ns(CLOCK_MONOTONIC) < burst_end);
        usleep(4000);
    } while (!sh.stop_burner.load() && clock_ns(CLOCK_MONOTONIC) - start < 2000 * ms);
    sh.burner_total_cpu = clock_ns(CLOCK_THREAD_CPUTIME_ID) - cpu_start;
    sh.burner_wall = clock_ns(CLOCK_MONOTONIC) - start;
    sh.checksum = value;
    return sh.stop_burner.load() ? 0 : 1;
}

int policy(Shared& sh, const Case& c, const Pipes& p, pid_t server, int chid) {
    if (!configure(sh.policy, policy_level(c), SCHED_FIFO)) return 1;
    const int coid = bind_to(server, chid);
    if (coid < 0 || !put(p.policy_ready[1], 'B') || !take(p.dispatch[0], 'D')) return 1;
    if (!c.hang) {
        usleep(30000);
        Request req = message(Operation::propose, 1);
        req.ankle_ctrl = 0.01;
        Reply ack{};
        if (send(coid, req, ack) || ack.status != RG_IGNORED || ack.ankle_ctrl != 0) return 1;
        sh.proposal_ack = ack.effective_priority;
        if (!put(p.policy_ready[1], 'A')) return 1;
    }
    return take(p.finished[0], 'F') ? 0 : 1;
}

struct Pending { int coid, priority; Shared* shared; Reply result{}; int err = EIO; };
void* register_sample(void* raw) {
    auto& p = *static_cast<Pending*>(raw);
    if (!configure(p.shared->collector, p.priority, SCHED_FIFO)) return nullptr;
    auto req = message(Operation::register_observation, 1);
    req.valid = 1; req.sim_time_s = 1; req.com_z_m = 0.8;
    p.err = send(p.coid, req, p.result);
    return nullptr;
}

int ingress(Shared& sh, const Case& c, const Pipes& p, pid_t server, int chid) {
    if (!configure(sh.ingress, ingress_level(c), SCHED_FIFO)) return 1;
    const int coid = bind_to(server, chid);
    if (coid < 0 || !take(p.policy_ready[0], 'B')) return 1;
    const uint64_t before_cpu = sh.burner_cpu.load(std::memory_order_acquire);
    sh.before_ns = clock_ns(CLOCK_MONOTONIC);
    Pending request{coid, ingress_level(c), &sh};
    pthread_t collector{};
    if (pthread_create(&collector, nullptr, register_sample, &request)) return 1;
    for (int retry = 0; retry < 150; ++retry) {
        Reply r{};
        int err = send(coid, message(Operation::check_registered, 1), r);
        if (err == ESTALE) { usleep(1000); continue; }
        if (err || r.status != RG_REGISTERED || !put(p.dispatch[1], 'D')) return 1;
        sh.dispatch = r.effective_priority;
        break;
    }
    if (sh.dispatch < 0 || pthread_join(collector, nullptr) || request.err) return 1;
    sh.after_ns = clock_ns(CLOCK_MONOTONIC);
    sh.overlap_cpu = sh.burner_cpu.load(std::memory_order_acquire) - before_cpu;
    const Reply& r = request.result;
    sh.terminal_level = r.effective_priority; sh.status = r.status; sh.reason = r.reason;
    sh.control = r.ankle_ctrl; sh.received = r.received_ns; sh.decided = r.decided_ns;
    if (!c.hang) {
        Reply stop{};
        if (!take(p.policy_ready[0], 'A') || send(coid, message(Operation::stop, 2), stop) || stop.status != RG_STOP) return 1;
    }
    return put(p.finished[1], 'F') ? 0 : 1;
}

bool joined(pid_t pid) {
    int code{};
    pid_t found;
    do { found = waitpid(pid, &code, 0); } while (found < 0 && errno == EINTR);
    return found == pid && WIFEXITED(code) && WEXITSTATUS(code) == 0;
}

int trial(Shared& sh, const Case& c) {
    alarm(4);
    const pid_t server = getpid();
    // Children explicitly choose levels from the original launch level, even if the
    // service thread is subsequently boosted by IPC.
    const int chid = create_supervisor_channel(c.fixed);
    Pipes p{};
    if (chid < 0 || pipe(p.policy_ready) || pipe(p.dispatch) || pipe(p.finished)) return 1;
    pid_t burn = -1;
    if (c.load) {
        burn = fork();
        if (burn == 0) { alarm(3); _exit(burner(sh, c)); }
        if (burn < 0) return 1;
        for (int i = 0; !sh.burner_cpu.load() && i < 300; ++i) usleep(1000);
        if (!sh.burner_cpu.load()) return 1;
    }
    const pid_t policy_pid = fork();
    if (policy_pid == 0) { alarm(3); _exit(policy(sh,c,p,server,chid)); }
    if (policy_pid < 0) return 1;
    const pid_t ingress_pid = fork();
    if (ingress_pid == 0) { alarm(3); _exit(ingress(sh,c,p,server,chid)); }
    if (ingress_pid < 0 || !configure(sh.supervisor, c.launch - 2, SCHED_FIFO)) return 1;
    sh.service_error = serve_supervisor(chid, {ingress_pid, policy_pid, 1, watchdog, 0.02});
    const bool in_ok = joined(ingress_pid);
    const bool policy_ok = joined(policy_pid);
    sh.stop_burner.store(true);
    const bool load_ok = !c.load || joined(burn);
    return in_ok && policy_ok && load_ok && sh.service_error == (c.hang ? ETIMEDOUT : 0) ? 0 : 1;
}

bool outcome(const Shared& sh, const Case& c) {
    if (!sh.received || sh.decided < sh.received || sh.after_ns <= sh.before_ns ||
        sh.dispatch != (c.fixed ? c.launch - 2 : ingress_level(c))) return false;
    if (c.load && (sh.burner_wall == 0 || sh.burner_total_cpu == 0 ||
        sh.overlap_cpu < (sh.after_ns - sh.before_ns) / 20)) return false;
    const uint64_t elapsed = sh.decided - sh.received;
    if (c.hang) return sh.status == RG_STOP && sh.reason == RG_TIMEOUT && sh.control == 0 && elapsed >= watchdog;
    const int expected = c.fixed ? c.launch - 2 : policy_level(c);
    return sh.status == RG_APPROVED && sh.reason == RG_OK && sh.control == 0.01 &&
           elapsed < watchdog && sh.terminal_level == expected && sh.proposal_ack == expected;
}
void role(const char* key, const Role& role) {
    std::printf(" %s=%d,%d,%d,%d,%u,%d", key, role.requested, role.assigned, role.effective, role.policy, role.mask, role.error);
}

bool run_case(const Case& c) {
    void* memory = mmap(nullptr, sizeof(Shared), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0);
    if (memory == MAP_FAILED) return false;
    auto* sh = new(memory) Shared{};
    const pid_t child = fork();
    if (child == 0) _exit(trial(*sh, c));
    const bool completed = child > 0 && joined(child);
    const bool passed = completed && outcome(*sh,c);
    std::printf("trial=%d load=%d fixed=%d high=%d hang=%d complete=%d pass=%d",c.rep,c.load,c.fixed,c.high,c.hang,completed,passed);
    role("server", sh->supervisor); role("ingress", sh->ingress); role("collector", sh->collector);
    role("policy", sh->policy); role("burner", sh->burner);
    std::printf(" dispatch=%d proposal=%d terminal=%d status=%u reason=%u ctrl=%.9f rx=%" PRIu64
                " decision=%" PRIu64 " from=%" PRIu64 " to=%" PRIu64 " load_cpu=%" PRIu64
                " burner_cpu=%" PRIu64 " burner_wall=%" PRIu64 " checksum=%u service_errno=%d\n",
                sh->dispatch,sh->proposal_ack,sh->terminal_level,sh->status,sh->reason,sh->control,sh->received,sh->decided,
                sh->before_ns,sh->after_ns,sh->overlap_cpu,sh->burner_total_cpu,sh->burner_wall,sh->checksum,sh->service_error);
    std::fflush(stdout);
    sh->~Shared();
    munmap(memory,sizeof(Shared));
    return passed;
}
}

int main(int argc, char** argv) {
    bool smoke = argc == 2 && !std::strcmp(argv[1], "smoke");
    if (!smoke && (argc != 2 || std::strcmp(argv[1],"matrix"))) return 2;
    sched_param p{};
    if (sched_getparam(0,&p) == -1) return 1;
    const int base = std::min(10, p.sched_priority);
    if (base - 4 < sched_get_priority_min(SCHED_FIFO)) return 77;
    std::printf("scheduling_fixture=v1 online_cpus=%ld launch=%d baseline=%d fifo=%d rr=%d mode=%s\n",
                sysconf(_SC_NPROCESSORS_ONLN),p.sched_priority,base,SCHED_FIFO,SCHED_RR,argv[1]);
    std::fflush(stdout);
    bool ok = true;
    for (int rep=0; rep < (smoke ? 1 : 3); ++rep) {
        for (int i=0; i < (smoke ? 1 : 16); ++i) {
            const int cell=(i+5*rep)%16;
            Case c{bool(cell&1),bool(cell&2),bool(cell&4),bool(cell&8),base,rep};
            if (!run_case(c)) ok=false;
        }
    }
    return ok ? 0 : 1;
}
