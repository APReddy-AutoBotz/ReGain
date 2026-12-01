// Test-only native timing wrapper. The build script redirects selected calls
// from separate production objects; the deployed G2 runtime is unchanged.
#include "observation_reader.h"
#include "supervisor_service.h"
#include "../core/policy.h"
#include "../supervision/guard.h"
#include <sys/mman.h>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <pthread.h>
#include <unistd.h>
#include <atomic>
#include <cerrno>
#include <cinttypes>
#include <cstdio>
#include <cstring>
#include <new>

int regain_paced_entry(int, char**);
namespace {
constexpr unsigned capacity = 260;
struct Span { uint64_t start = 0, end = 0; };
struct Row {
    Span decode{}, registration{}, policy{}, proposal{};
    uint64_t dispatch_ack = 0, register_return = 0, cpu_open = 0, cpu_close = 0;
};
struct Capture {
    Row row[capacity]{};
    unsigned decoder_mask = 0, supervisor_mask = 0, worker_mask = 0, dispatch_mask = 0;
    std::atomic<unsigned> overflow{0};
    std::atomic<uint64_t> load_cpu{0};
    std::atomic<bool> stop{false};
    uint64_t load_total_cpu = 0, load_wall = 0;
    unsigned load_mask = 0;
    int load_policy = -1, load_priority = -1, load_effective = -1;
    uint32_t accumulator = 0;
};
static_assert(std::atomic<uint64_t>::is_always_lock_free);
Capture* capture = nullptr;
thread_local Span policy_call;

uint64_t now(clockid_t id = CLOCK_MONOTONIC) {
    timespec t{};
    if (clock_gettime(id, &t) == -1) return 0;
    return uint64_t(t.tv_sec) * 1000000000 + uint64_t(t.tv_nsec);
}
int64_t duration(const Span& v) {
    return v.start && v.end >= v.start ? static_cast<int64_t>(v.end - v.start) : -1;
}
unsigned current_mask() {
    unsigned mask = 0;
    return ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET, &mask) == -1 ? 0 : mask;
}
bool pin_descendants() {
    const long cpus = sysconf(_SC_NPROCESSORS_ONLN);
    if (cpus < 1 || cpus > 32) return false;
    struct { int words; unsigned run, inherit; } set{1, 1, 1}, readback{1, 0, 0};
    return ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, &set) == 0 &&
           ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, &readback) == 0 &&
           readback.run == 1 && readback.inherit == 1;
}
Row* slot(uint32_t seq) {
    if (seq >= 1 && seq <= capacity) return &capture->row[seq - 1];
    capture->overflow.fetch_add(1, std::memory_order_relaxed);
    return nullptr;
}
int burn(int priority) {
    close(STDIN_FILENO); close(STDOUT_FILENO); close(STDERR_FILENO);
    alarm(13);
    sched_param p{};
    p.sched_priority = priority;
    if (pthread_setschedparam(pthread_self(), SCHED_RR, &p) != 0 ||
        pthread_getschedparam(pthread_self(), &capture->load_policy, &p) != 0) return 1;
    capture->load_mask = current_mask();
    capture->load_priority = p.sched_priority;
    capture->load_effective = p.sched_curpriority;
    if (capture->load_mask != 1 || capture->load_policy != SCHED_RR ||
        capture->load_priority != priority || capture->load_effective != priority) return 1;
    const uint64_t start = now(), initial = now(CLOCK_THREAD_CPUTIME_ID);
    if (!start || !initial) return 1;
    uint32_t accumulator = 1;
    do {
        const uint64_t end = now() + 6000000;
        do {
            for (int i = 0; i < 1024; ++i) accumulator = 1664525u * accumulator + 1013904223u;
            capture->load_cpu.store(now(CLOCK_THREAD_CPUTIME_ID), std::memory_order_release);
        } while (now() < end);
        usleep(4000);
    } while (!capture->stop.load() && now() - start < 12000000000ULL);
    capture->load_total_cpu = now(CLOCK_THREAD_CPUTIME_ID) - initial;
    capture->load_wall = now() - start;
    capture->accumulator = accumulator;
    return capture->stop.load() ? 0 : 1;
}
bool reaped(pid_t child) {
    int status = 0;
    pid_t found;
    do { found = waitpid(child, &status, 0); } while (found < 0 && errno == EINTR);
    return found == child && WIFEXITED(status) && WEXITSTATUS(status) == 0;
}
void emit(const char* session, bool loaded, int rc, bool worker_ok) {
    unsigned rows = 0;
    for (unsigned i = 0; i < capacity; ++i) {
        const Row& r = capture->row[i];
        if (!r.decode.start) continue;
        ++rows;
        std::fprintf(stderr,
            "PACE %u,%" PRId64 ",%" PRId64 ",%" PRId64 ",%" PRId64 ",%" PRIu64 ",%" PRIu64
            ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n", i + 1, duration(r.decode), duration(r.registration),
            duration(r.policy), duration(r.proposal), r.decode.start, r.register_return, r.dispatch_ack,
            r.cpu_open, r.cpu_close);
    }
    std::fprintf(stderr, "PACE_META session=%s loaded=%d native_rc=%d worker_ok=%d rows=%u overflow=%u "
        "decode_mask=%u policy_mask=%u supervisor_mask=%u dispatch_mask=%u load_mask=%u "
        "load_policy=%d load_assigned=%d load_effective=%d load_cpu=%" PRIu64 " load_wall=%" PRIu64
        " checksum=%u\n", session, loaded, rc, worker_ok, rows, capture->overflow.load(), capture->decoder_mask,
        capture->worker_mask, capture->supervisor_mask, capture->dispatch_mask, capture->load_mask, capture->load_policy,
        capture->load_priority, capture->load_effective, capture->load_total_cpu, capture->load_wall, capture->accumulator);
}
}

namespace regain::qnx {
bool paced_decode(const char* body, size_t bytes, const char* session, uint32_t seq, GuestObservation& out) {
    if (seq == 1) capture->decoder_mask = current_mask();
    const uint64_t cpu = capture->load_cpu.load(std::memory_order_acquire);
    const uint64_t begin = now();
    const bool ok = read_observation_body(body, bytes, session, seq, out);
    const uint64_t end = now();
    if (Row* r = slot(seq)) { r->decode = {begin,end}; r->cpu_open = cpu; }
    return ok;
}
}

extern "C" int paced_propose(PolicyState* state, const WalkerSensors* obs, int arm, double weight,
                             double envelope, double period, WalkerCandidate* candidate) {
    if (!capture->worker_mask) capture->worker_mask = current_mask();
    policy_call.start = now();
    const int result = regain_propose(state, obs, arm, weight, envelope, period, candidate);
    policy_call.end = now();
    return result;
}

extern "C" void paced_guard(rg_guard_state* state, const rg_event* event, rg_decision* out) {
    if (event->kind != RG_REGISTER && event->kind != RG_PROPOSE) {
        rg_guard_dispatch(state, event, out);
        return;
    }
    if (!capture->supervisor_mask) capture->supervisor_mask = current_mask();
    const uint64_t begin = now();
    rg_guard_dispatch(state, event, out);
    const uint64_t end = now();
    if (Row* r = slot(event->seq)) {
        (event->kind == RG_REGISTER ? r->registration : r->proposal) = {begin,end};
    }
}

extern "C" long paced_send(int coid, const void* data, size_t bytes, void* out, size_t out_bytes) {
    // MsgSend must immediately follow the production TimerTimeout in the caller.
    const long result = MsgSend(coid, data, bytes, out, out_bytes);
    const int saved_errno = errno;
    using namespace regain::qnx;
    if (bytes == sizeof(Request) && out_bytes == sizeof(Reply)) {
        const auto& req = *static_cast<const Request*>(data);
        if (req.operation == Operation::propose) {
            if (Row* r = slot(req.seq)) r->policy = policy_call;
        } else if (req.operation == Operation::register_observation) {
            if (Row* r = slot(req.seq)) {
                r->register_return = now();
                r->cpu_close = capture->load_cpu.load(std::memory_order_acquire);
            }
        } else if (req.operation == Operation::check_registered && result >= 0 &&
                   static_cast<const Reply*>(out)->status == RG_REGISTERED) {
            if (Row* r = slot(req.seq)) r->dispatch_ack = now();
            if (req.seq == 1) capture->dispatch_mask = current_mask();
        }
    }
    errno = saved_errno;
    return result;
}

int main(int argc, char** argv) {
    if ((argc != 6 && argc != 7) || (argc == 7 && std::strcmp(argv[6], "tcp"))) return 2;
    int priority = 0;
    if (!std::strcmp(argv[5], "load=7")) priority = 7;
    else if (!std::strcmp(argv[5], "load=8") || !std::strcmp(argv[5], "load")) priority = 8;
    else if (std::strcmp(argv[5], "idle")) return 2;
    if (!pin_descendants()) { std::perror("paced affinity"); return 1; }
    void* mem = mmap(nullptr, sizeof(Capture), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0);
    if (mem == MAP_FAILED) return 1;
    capture = new(mem) Capture{};
    const bool loaded = priority != 0;
    pid_t worker = -1;
    if (loaded) {
        worker = fork();
        if (worker == 0) _exit(burn(priority));
        if (worker == -1) return 1;
        for (int i = 0; i < 250 && !capture->load_cpu.load(std::memory_order_acquire); ++i) usleep(4000);
    }
    const bool ready = !loaded || capture->load_cpu.load(std::memory_order_acquire);
    if (argc == 7) argv[5] = argv[6];
    const int rc = ready ? regain_paced_entry(argc - 1, argv) : 1;
    capture->stop.store(true);
    const bool worker_ok = !loaded || reaped(worker);
    emit(argv[1], loaded, rc, worker_ok);
    capture->~Capture();
    munmap(mem, sizeof(Capture));
    return !worker_ok ? 1 : rc;
}
