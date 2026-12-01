// QNX guest acceptance probe for one virtual command, no physical device I/O.
#include "supervisor_service.h"
#include "../supervision/guard.h"
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <unistd.h>
#include <algorithm>
#include <cerrno>
#include <cinttypes>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <ctime>
#include <initializer_list>
#include <iterator>
#ifdef REGAIN_T16_PROBE
#include "supervisor_race_hooks.h"
#include <atomic>
#include <new>
#include <sys/mman.h>
#endif

namespace {
using namespace regain::qnx;
uint64_t generation = 1;
constexpr uint64_t budget = 500000000, client_budget = 5000000000;
constexpr int fixture_wait_ms = 8000;
constexpr double candidate = 0.01;

// QNX's unbuffered stdio can split a printf across many writes. Give the
// shared capture file one write per bounded diagnostic record from each PID.
void print_line(const char* format, ...) __attribute__((format(printf, 1, 2)));
void print_line(const char* format, ...) {
    char row[512];
    va_list args;
    va_start(args, format);
    const int count = std::vsnprintf(row, sizeof(row), format, args);
    va_end(args);
    if (count < 0 || static_cast<size_t>(count) >= sizeof(row)) _exit(1);
    ssize_t wrote;
    do { wrote = write(STDOUT_FILENO, row, static_cast<size_t>(count)); } while (wrote < 0 && errno == EINTR);
    if (wrote != count) _exit(1);
}

struct Endpoint { pid_t pid; int chid; };
struct Identities { pid_t ingress, policy; };
enum class Case { approve, hang, stale, cancel, disconnect, unblock, priority
#ifdef REGAIN_T16_PROBE
    , cancel_before, cancel_at, late, crash, race_hang, stale_timer, failed_delivery, fresh_reuse
#endif
};
struct Trial { Case scenario; bool fixed; int server_priority; };

bool expects_approval(Case c) {
    return c == Case::approve || c == Case::stale || c == Case::priority;
}

int expected_service_errno(Case c) {
#ifdef REGAIN_T16_PROBE
    if (c == Case::race_hang || c == Case::late || c == Case::cancel_at) return ETIMEDOUT;
    if (c == Case::cancel_before) return ECANCELED;
    if (c == Case::crash) return ENOTCONN;
    if (c == Case::failed_delivery) return ESRCH;
#endif
    if (c == Case::hang) return ETIMEDOUT;
    if (c == Case::disconnect) return ENOTCONN;
    if (c == Case::cancel || c == Case::unblock) return ECANCELED;
    return 0;
}

bool set_probe_priority(const Trial& t, int offset, const char* role) {
    if (t.scenario != Case::priority) return true;
    // Modify only fixture threads. All requested priorities are at or below
    // the launcher's original assigned priority. Preserve scheduling policy.
    const int target = t.server_priority - offset;
    const int set_error = pthread_setschedprio(pthread_self(), target);
    sched_param param{};
    int scheduler = -1;
    const int get_error = pthread_getschedparam(pthread_self(), &scheduler, &param);
    print_line("priority_role=%s scheduler=%d requested=%d assigned=%d effective=%d set_error=%d get_error=%d\n",
                role, scheduler, target, param.sched_priority, param.sched_curpriority, set_error, get_error);
    return !set_error && !get_error && param.sched_priority == target;
}

bool priority_at_reply(const Trial& t, const char* stage, int sender_offset, const Reply& r) {
    if (t.scenario != Case::priority) return true;
    const int expected = t.fixed ? t.server_priority : t.server_priority - sender_offset;
    print_line("priority_stage=%s fixed=%d sender=%d server_assigned=%d server_effective=%d expected_effective=%d\n",
                stage, t.fixed, t.server_priority - sender_offset, r.assigned_priority, r.effective_priority, expected);
    // The guest reports the sender level in both fields on this channel.
    // Retain both samples; inheritance is measured by the effective level.
    return r.effective_priority == expected && (!t.fixed || r.assigned_priority == t.server_priority);
}

// Pipes coordinate the fixture only. The supervisor receives every request
// via QNX message passing. Each pipe record is small and has a single writer.
struct Pipe { int fds[2]; };
enum PipeId { config, channel, ingress_start, policy_start, policy_ready, dispatch, finish, pipe_count };
using Pipes = Pipe[pipe_count];

void keep(const Pipes& pipes, std::initializer_list<int> needed) {
    for (auto& pipe : pipes)
        for (int fd : pipe.fds)
            if (std::find(needed.begin(), needed.end(), fd) == needed.end()) close(fd);
}

template<class T> bool read_record(int fd, T& record) {
    pollfd p{fd, POLLIN, 0};
    if (poll(&p, 1, fixture_wait_ms) != 1 || !(p.revents & POLLIN)) return false;
    return read(fd, &record, sizeof(record)) == static_cast<ssize_t>(sizeof(record));
}
template<class T> bool write_record(int fd, const T& record) {
    return write(fd, &record, sizeof(record)) == static_cast<ssize_t>(sizeof(record));
}

uint64_t now_ns() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC, &t) == -1) return 0;
    return static_cast<uint64_t>(t.tv_sec) * 1000000000 + static_cast<uint64_t>(t.tv_nsec);
}

Request request(Operation op, uint32_t seq) {
    Request r{};
    r.version = regain::qnx::local_abi_version;
    r.bytes = sizeof(r);
    r.operation = op;
    r.generation = generation;
    r.seq = seq;
    return r;
}

int exchange(int coid, const Request& req, Reply& reply, uint64_t timeout = client_budget) {
    if (TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY,
                     nullptr, &timeout, nullptr) == -1) return errno;
    if (MsgSend(coid, &req, sizeof(req), &reply, sizeof(reply)) == -1) return errno;
    if (reply.version != regain::qnx::local_abi_version || reply.bytes != sizeof(reply) || reply.generation != generation ||
        reply.seq != req.seq) return EPROTO;
    return 0;
}

int attach_and_bind(const Endpoint& server) {
    const int coid = ConnectAttach(0, server.pid, server.chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) { std::perror("ConnectAttach"); return -1; }
    Reply reply{};
    const int err = exchange(coid, request(Operation::bind, 0), reply);
    if (err || reply.status != RG_IGNORED) {
        std::fprintf(stderr, "bind_error=%d status=%u\n", err, reply.status);
        ConnectDetach(coid);
        return -1;
    }
    return coid;
}

struct Registration { int coid; Request observation; uint64_t client_timeout; Reply terminal{}; int error = EIO; };
void* collect(void* argument) {
    auto& job = *static_cast<Registration*>(argument);
    job.error = exchange(job.coid, job.observation, job.terminal, job.client_timeout);
    return nullptr;
}

bool expected_error(int coid, const char* injection, const Request& m, int expected) {
    Reply reply{};
    const int err = exchange(coid, m, reply);
    print_line("injection=%s seq=%u generation=%" PRIu64 " errno=%d expected_errno=%d\n",
                injection, m.seq, m.generation, err, expected);
    return err == expected;
}

int release_policy(int coid, const Pipes& pipes, const Request& observation, const Trial& t) {
    const uint64_t start = now_ns();
    if (!start) return EIO;
    // An early dispatch check may be received before the collector's REGISTER.
    // Sleep between attempts; only the positive acknowledgement releases work.
    for (;;) {
        Reply ready{};
        const int err = exchange(coid, request(Operation::check_registered, observation.seq), ready);
        if (err == 0) {
            if (ready.status != RG_REGISTERED || !priority_at_reply(t, "dispatch-check", 1, ready)) return EPROTO;
            if (t.scenario == Case::stale && !expected_error(coid, "wrong-role",
                    request(Operation::propose, observation.seq), EPERM)) return EPROTO;
            print_line("ingress pid=%d seq=%u registered_before_dispatch=1\n", static_cast<int>(getpid()), observation.seq);
            return write_record(pipes[dispatch].fds[1], observation) ? 0 : EIO;
        }
        if (err != ESTALE) return err;
        const uint64_t now = now_ns();
        if (!now || now - start >= client_budget) return ETIMEDOUT;
        usleep(1000);
    }
}

int ingress(const Pipes& p, const Trial& t) {
    keep(p, {p[ingress_start].fds[0], p[policy_ready].fds[0], p[dispatch].fds[1], p[finish].fds[1]});
    Endpoint ep{};
    if (!read_record(p[ingress_start].fds[0], ep) || !set_probe_priority(t, 1, "ingress")) return 1;
    const int coid = attach_and_bind(ep);
    char bound = 0;
    if (coid == -1 || !read_record(p[policy_ready].fds[0], bound) || bound != 'B') return 1;
    Registration job{coid, request(Operation::register_observation, 1),
                     t.scenario == Case::unblock ? 200000000 : client_budget};
    job.observation.valid = 1;
    job.observation.pitch_rad = 0.05;
    job.observation.com_z_m = 0.80;
    pthread_t thread{};
    if (pthread_create(&thread, nullptr, collect, &job) != 0) return 1;
    const int released = release_policy(coid, p, job.observation, t);
    bool canceled = false;
    if (!released && t.scenario == Case::cancel) {
        Reply confirmation{};
        const int err = exchange(coid, request(Operation::cancel, 1), confirmation);
        print_line("cancel_ack seq=%u status=%u errno=%d\n", confirmation.seq, confirmation.status, err);
        canceled = !err && confirmation.status == RG_STOP;
    }
    if (pthread_join(thread, nullptr) != 0) return 1;
    const Reply& r = job.terminal;
    print_line("ingress_terminal seq=%u status=%u reason=%u ctrl=%.9f received_ns=%" PRIu64
                " decided_ns=%" PRIu64 " assigned=%d effective=%d register_error=%d dispatch_error=%d\n",
                r.seq, r.status, r.reason, r.ankle_ctrl, r.received_ns, r.decided_ns,
                r.assigned_priority, r.effective_priority, job.error, released);
    bool passed = !released && !job.error && r.received_ns && r.decided_ns >= r.received_ns;
    const uint64_t elapsed = r.decided_ns - r.received_ns;
    if (t.scenario == Case::hang) {
        passed = passed && r.status == RG_STOP && r.reason == RG_TIMEOUT && r.ankle_ctrl == 0 && elapsed >= budget;
    } else if (t.scenario == Case::cancel || t.scenario == Case::disconnect) {
        const unsigned expected = t.scenario == Case::cancel ? RG_CANCELED : RG_DISCONNECTED;
        passed = passed && r.status == RG_STOP && r.reason == expected && r.ankle_ctrl == 0 &&
                 (t.scenario != Case::cancel || canceled);
    } else if (t.scenario == Case::unblock) {
        // MsgError terminates the original send. Its reply buffer carries no
        // valid terminal packet and cannot be counted as a delivered command.
        passed = !released && job.error == ECANCELED && r.version == 0;
    } else {
        passed = passed && r.status == RG_APPROVED && r.reason == RG_OK && r.ankle_ctrl == candidate &&
                 elapsed < budget && priority_at_reply(t, "retained-ingress", 2, r);
        if (t.scenario == Case::stale || t.scenario == Case::priority) {
            // A higher-priority STOP sent here can boost the server before
            // it samples its priority for the lower-priority proposal ACK.
            char policy_checked = 0;
            passed = read_record(p[policy_ready].fds[0], policy_checked) && policy_checked == 'D' && passed;
        }
        Reply stopped{};
        const int err = exchange(coid, request(Operation::stop, 1), stopped);
        passed = passed && err == 0 && stopped.status == RG_STOP;
    }
    const bool finished = write_record(p[finish].fds[1], 'F');
    ConnectDetach(coid);
    return passed && finished ? 0 : 1;
}

int policy(const Pipes& p, const Trial& t) {
    keep(p, {p[policy_start].fds[0], p[policy_ready].fds[1], p[dispatch].fds[0], p[finish].fds[0]});
    Endpoint ep{};
    if (!read_record(p[policy_start].fds[0], ep) || !set_probe_priority(t, 2, "policy")) return 1;
    const int coid = attach_and_bind(ep);
    if (coid == -1 || !write_record(p[policy_ready].fds[1], 'B')) return 1;
    Request observation{};
    if (!read_record(p[dispatch].fds[0], observation) || observation.seq != 1 ||
        observation.operation != Operation::register_observation || observation.generation != generation) return 1;
    print_line("policy pid=%d seq=1 withholding_proposal=%d\n", static_cast<int>(getpid()), !expects_approval(t.scenario));
    if (expects_approval(t.scenario)) {
        auto m = request(Operation::propose, observation.seq);
        m.ankle_ctrl = candidate; // fixed legal fixture proposal for the acceptance test
        if (t.scenario == Case::stale) {
            auto other = m;
            ++other.seq;
            if (!expected_error(coid, "skipped-sequence", other, ESTALE)) return 1;
            other = m;
            --other.generation;
            if (!expected_error(coid, "old-generation", other, ESTALE)) return 1;
        }
        Reply r{};
        const int err = exchange(coid, m, r);
        print_line("policy_ack status=%u ctrl=%.9f errno=%d\n", r.status, r.ankle_ctrl, err);
        if (err || r.status != RG_IGNORED || r.ankle_ctrl != 0 || !priority_at_reply(t, "proposal-ack", 2, r)) return 1;
        if (t.scenario == Case::stale && !expected_error(coid, "duplicate-settled-proposal", m, ESTALE)) return 1;
        if ((t.scenario == Case::stale || t.scenario == Case::priority) &&
            !write_record(p[policy_ready].fds[1], 'D')) return 1;
    } else if (t.scenario == Case::disconnect) {
        const int rc = ConnectDetach(coid);
        print_line("injection=policy-disconnect seq=1 rc=%d\n", rc);
        if (rc == -1) return 1;
    }
    // The process remains alive through the terminal result. Only the explicit
    // disconnect case drops the channel connection early.
    char done = 0;
    const bool ok = read_record(p[finish].fds[0], done) && done == 'F';
    if (t.scenario != Case::disconnect) ConnectDetach(coid);
    return ok ? 0 : 1;
}

#ifdef REGAIN_T16_PROBE
// Shared only by children of this disposable launcher. A writer publishes
// individual application events; the tested controller never reads a policy
// command from this page.
struct RaceState {
    std::atomic<uint64_t> deadline[3]{};
    std::atomic<int> sender_tid[3]{}, decisions[3]{}, attempts[3]{}, errors[3]{};
    std::atomic<unsigned> status[3]{}, reason[3]{};
    std::atomic<int> stale_pulses{}, channel_closed{};
};
static_assert(std::atomic<int>::is_always_lock_free && std::atomic<uint64_t>::is_always_lock_free);
RaceState* race_state = nullptr;
Case race_case = Case::approve;

bool is_race(Case scenario) { return scenario >= Case::cancel_before; }

bool wait_until(uint64_t target) {
    const timespec deadline{static_cast<time_t>(target / 1000000000), static_cast<long>(target % 1000000000)};
    int error;
    do { error = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &deadline, nullptr); } while (error == EINTR);
    return !error;
}

bool wait_for(const std::atomic<int>& flag) {
    const uint64_t end = now_ns() + client_budget;
    while (!flag.load() && now_ns() < end) usleep(1000);
    return flag.load() != 0;
}

bool unavailable(int error, const Reply& reply) {
    return (error == ESRCH || error == EBADF || error == ECANCELED) && reply.version == 0;
}

struct CollectRace {
    Registration jobs[2];
    int n;
};

void* collect_race(void* context) {
    auto& all = *static_cast<CollectRace*>(context);
    for (int i = 0; i < all.n; ++i) {
        // Reuse the same native sender thread across successive operations.
        if (i && !wait_until(race_state->deadline[1].load() - 200000000)) break;
        collect(&all.jobs[i]);
        if (all.jobs[i].error) break;
    }
    return nullptr;
}

int race_ingress(const Pipes& p, const Trial& t) {
    keep(p, {p[ingress_start].fds[0], p[policy_ready].fds[0], p[dispatch].fds[1], p[finish].fds[1]});
    Endpoint ep{};
    if (!read_record(p[ingress_start].fds[0], ep)) return 1;
    const int coid = attach_and_bind(ep);
    char bound = 0;
    if (coid == -1 || !read_record(p[policy_ready].fds[0], bound) || bound != 'B') return 1;
    CollectRace all{{{coid, request(Operation::register_observation, 1), client_budget},
                     {coid, request(Operation::register_observation, 2), client_budget}},
                    t.scenario == Case::stale_timer ? 2 : 1};
    for (int i = 0; i < all.n; ++i) {
        auto& m = all.jobs[i].observation;
        m.valid = 1; m.sim_time_s = 0.01 * i; m.pitch_rad = 0.05; m.com_z_m = 0.80;
    }
    pthread_t collector{};
    if (pthread_create(&collector, nullptr, collect_race, &all) != 0) return 1;
    for (int i = 0; i < all.n; ++i)
        if (release_policy(coid, p, all.jobs[i].observation, t)) return 1;
    if (t.scenario == Case::cancel_before || t.scenario == Case::cancel_at) {
        const uint64_t deadline = race_state->deadline[1].load();
        const uint64_t target = deadline - (t.scenario == Case::cancel_before ? 100000000 : 0);
        if (!deadline || !wait_until(target)) return 1;
        Reply ack{};
        const uint64_t sent = now_ns();
        const int err = exchange(coid, request(Operation::cancel, 1), ack);
        print_line("cancel target_ns=%" PRIu64 " sent_ns=%" PRIu64 " deadline_ns=%" PRIu64 " errno=%d ack_status=%u\n",
                   target, sent, deadline, err, ack.status);
        if (t.scenario == Case::cancel_before && (err || ack.status != RG_STOP)) return 1;
        if (t.scenario == Case::cancel_at && !(unavailable(err, ack) || (!err && ack.status == RG_STOP))) return 1;
    }
    if (pthread_join(collector, nullptr)) return 1;
    if (t.scenario == Case::failed_delivery) {
        const auto& j = all.jobs[0];
        print_line("ingress_delivery_lost errno=%d reply_version=%u\n", j.error, j.terminal.version);
        return j.error == ESRCH && j.terminal.version == 0 ? 0 : 1;
    }
    const bool approve = t.scenario == Case::stale_timer || t.scenario == Case::fresh_reuse;
    for (int i = 0; i < all.n; ++i) {
        const auto& j = all.jobs[i];
        const Reply& r = j.terminal;
        unsigned reason = RG_TIMEOUT;
        if (approve) reason = RG_OK;
        if (t.scenario == Case::cancel_before) reason = RG_CANCELED;
        if (t.scenario == Case::crash) reason = RG_DISCONNECTED;
        const uint64_t deadline = race_state->deadline[i + 1].load();
        print_line("ingress_result generation=%" PRIu64 " seq=%u errno=%d status=%u reason=%u command=%.3f"
                   " received_ns=%" PRIu64 " decided_ns=%" PRIu64 " deadline_ns=%" PRIu64 "\n",
                   r.generation, r.seq, j.error, r.status, r.reason, r.ankle_ctrl,
                   r.received_ns, r.decided_ns, deadline);
        if (j.error || r.seq != static_cast<unsigned>(i + 1) || r.status != (approve ? RG_APPROVED : RG_STOP) ||
            r.reason != reason || r.ankle_ctrl != (approve ? candidate : 0.0) || r.received_ns + budget != deadline ||
            r.decided_ns < r.received_ns || (r.decided_ns >= deadline) != (reason == RG_TIMEOUT)) return 1;
    }
    if (approve) {
        Reply ack{};
        if (exchange(coid, request(Operation::stop, all.n), ack) || ack.status != RG_STOP) return 1;
    }
    if (t.scenario != Case::crash && !write_record(p[finish].fds[1], 'F')) return 1;
    ConnectDetach(coid);
    return 0;
}

int race_policy(const Pipes& p, const Trial& t) {
    keep(p, {p[policy_start].fds[0], p[policy_ready].fds[1], p[dispatch].fds[0], p[finish].fds[0]});
    Endpoint ep{};
    if (!read_record(p[policy_start].fds[0], ep)) return 1;
    const int coid = attach_and_bind(ep);
    if (coid == -1 || !write_record(p[policy_ready].fds[1], 'B')) return 1;
    const int count = t.scenario == Case::stale_timer ? 2 : 1;
    for (int i = 1; i <= count; ++i) {
        Request obs{};
        if (!read_record(p[dispatch].fds[0], obs) || obs.seq != static_cast<unsigned>(i) ||
            obs.generation != generation || obs.operation != Operation::register_observation) return 1;
        print_line("policy_work generation=%" PRIu64 " seq=%u pid=%d\n", generation, obs.seq, static_cast<int>(getpid()));
        if (t.scenario == Case::crash) _exit(42);
        if (t.scenario == Case::cancel_before || t.scenario == Case::cancel_at || t.scenario == Case::race_hang) continue;
        auto m = request(Operation::propose, obs.seq);
        m.ankle_ctrl = candidate;
        if (t.scenario == Case::fresh_reuse) {
            auto old = m;
            --old.generation;
            if (!expected_error(coid, "prior-session-proposal", old, ESTALE)) return 1;
        }
        if (t.scenario == Case::late && !wait_until(race_state->deadline[i].load() + 50000000)) return 1;
        if (i == 2 && !wait_for(race_state->stale_pulses)) return 1;
        Reply ack{};
        const uint64_t sent = now_ns();
        const int err = exchange(coid, m, ack);
        print_line("policy_submission seq=%u sent_ns=%" PRIu64 " errno=%d reply_version=%u ack_status=%u\n",
                   m.seq, sent, err, ack.version, ack.status);
        if (t.scenario == Case::failed_delivery) {
            if (err != ESRCH || ack.version) return 1;
            ++m.seq;
            Reply next{};
            const int next_error = exchange(coid, m, next);
            print_line("old_channel_retry seq=%u errno=%d reply_version=%u\n", m.seq, next_error, next.version);
            return unavailable(next_error, next) ? 0 : 1;
        }
        if (t.scenario == Case::late) {
            if (!unavailable(err, ack)) return 1;
        } else if (err || ack.status != RG_IGNORED || ack.ankle_ctrl != 0) return 1;
    }
    char finished = 0;
    if (!read_record(p[finish].fds[0], finished) || finished != 'F') return 1;
    ConnectDetach(coid);
    return 0;
}

bool verify_race() {
    const int wanted = race_case == Case::stale_timer ? 2 : 1;
    bool ok = true;
    for (int seq = 1; seq <= 2; ++seq) {
        const int decisions = race_state->decisions[seq].load(), attempts = race_state->attempts[seq].load();
        const int err = race_state->errors[seq].load();
        print_line("terminal_audit seq=%d decisions=%d delivery_attempts=%d reply_errno=%d"
                   " logical_status=%u logical_reason=%u register_tid=%d\n",
                   seq, decisions, attempts, err, race_state->status[seq].load(), race_state->reason[seq].load(),
                   race_state->sender_tid[seq].load());
        const int n = seq <= wanted ? 1 : 0;
        if (decisions != n || attempts != n || err != (seq == 1 && race_case == Case::failed_delivery ? ESRCH : 0))
            ok = false;
    }
    if (race_case == Case::failed_delivery)
        ok = ok && race_state->channel_closed.load() && race_state->status[1].load() == RG_APPROVED;
    if (race_case == Case::stale_timer)
        ok = ok && race_state->stale_pulses.load() == 1 && race_state->sender_tid[1].load() > 0 &&
             race_state->sender_tid[1].load() == race_state->sender_tid[2].load();
    return ok;
}

int run_race_suite(const char* path) {
    const char* names[] = {"deadline-before", "deadline-at", "late-proposal", "policy-crash", "race-hang",
                           "stale-timer", "failed-delivery", "fresh-reuse"};
    bool ok = true;
    for (const char* name : names) {
        const pid_t pid = fork();
        if (pid < 0) return 1;
        if (!pid) {
            execl(path, path, name, static_cast<char*>(nullptr));
            _exit(127);
        }
        int status = 0;
        pid_t result;
        do { result = waitpid(pid, &status, 0); } while (result == -1 && errno == EINTR);
        const int rc = result == pid && WIFEXITED(status) ? WEXITSTATUS(status) : -1;
        print_line("race_case=%s exit=%d\n", name, rc);
        if (rc) ok = false;
    }
    print_line("native_t16_suite=%s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
#endif

int supervisor(const Pipes& p, const Trial& t) {
    keep(p, {p[config].fds[0], p[channel].fds[1]});
    Identities ids{};
    if (!read_record(p[config].fds[0], ids) || !set_probe_priority(t, 0, "supervisor")) return 1;
    const int chid = create_supervisor_channel(t.fixed);
    if (chid == -1) { std::perror("ChannelCreate"); return 1; }
    const Endpoint ep{getpid(), chid};
    if (!write_record(p[channel].fds[1], ep)) { ChannelDestroy(chid); return 1; }
    const Session session{ids.ingress, ids.policy, generation, budget, 0.02};
    const int err = serve_supervisor(chid, session);
    print_line("supervisor pid=%d service_errno=%d expected_errno=%d\n",
                static_cast<int>(getpid()), err, expected_service_errno(t.scenario));
    return err == expected_service_errno(t.scenario) ? 0 : 1;
}

bool collect_children(pid_t (&children)[3], bool startup_ok) {
    const uint64_t start = now_ns();
    bool ok = startup_ok && start;
    for (;;) {
        bool live = false;
        for (pid_t& pid : children) {
            if (pid <= 0) continue;
            int status = 0;
            const pid_t result = waitpid(pid, &status, WNOHANG);
            if (result == pid) {
                print_line("child pid=%d wait_status=%d\n", static_cast<int>(pid), status);
                int expected_exit = 0;
#ifdef REGAIN_T16_PROBE
                if (race_case == Case::crash && &pid == &children[2]) expected_exit = 42;
#endif
                pid = 0;
                if (!WIFEXITED(status) || WEXITSTATUS(status) != expected_exit) ok = false;
            } else if (result == -1 && errno != EINTR) {
                if (errno == ECHILD) pid = 0;
                ok = false;
            } else live = true;
        }
        if (!ok || !live) break;
        const uint64_t now = now_ns();
        if (!now || now - start > 15000000000ULL) { ok = false; break; }
        usleep(5000);
    }
    // Positive PIDs belong to this launcher and have not been reaped. No
    // process-group kill, stale PID reuse, or surviving client on failure.
    for (pid_t pid : children) if (pid > 0) kill(pid, SIGKILL);
    for (pid_t pid : children) if (pid > 0) {
        int status;
        while (waitpid(pid, &status, 0) == -1 && errno == EINTR) {}
    }
    return ok;
}
}

#ifdef REGAIN_T16_PROBE
namespace regain::qnx::race {
void before_arm(uint32_t seq, uint64_t deadline_ns, int tid) {
    if (!race_state) return;
    if (!seq || seq > 2) _exit(1);
    race_state->sender_tid[seq].store(tid);
    race_state->deadline[seq].store(deadline_ns);
    if (race_case == Case::stale_timer && seq == 2) {
        const uint64_t old = race_state->deadline[1].load();
        const uint64_t entered = now_ns();
        if (entered >= old || !wait_until(old + 10000000) || now_ns() >= deadline_ns) _exit(1);
        print_line("old_timer_expiry previous_deadline_ns=%" PRIu64 " new_registration_hook_ns=%" PRIu64
                   " rearm_ns=%" PRIu64 " new_deadline_ns=%" PRIu64 "\n", old, entered, now_ns(), deadline_ns);
    }
}

void timer_received(uint32_t pending_seq, uint64_t now) {
    if (!race_state || race_case != Case::stale_timer || pending_seq != 2) return;
    print_line("timer_pulse pending_seq=%u observed_ns=%" PRIu64 " old_deadline_ns=%" PRIu64
               " current_deadline_ns=%" PRIu64 "\n",
               pending_seq, now, race_state->deadline[1].load(), race_state->deadline[2].load());
    if (now >= race_state->deadline[1].load() && now < race_state->deadline[2].load())
        race_state->stale_pulses.fetch_add(1);
}

void before_terminal(int& chid, uint32_t seq, uint32_t status, uint32_t reason) {
    if (!race_state) return;
    if (!seq || seq > 2) _exit(1);
    race_state->decisions[seq].fetch_add(1);
    race_state->status[seq].store(status);
    race_state->reason[seq].store(reason);
    if (race_case == Case::failed_delivery) {
        // Ordinary shutdown of the channel owned by this disposable server.
        // Let the real terminal MsgReply report the outcome of lost clients.
        const int rc = ChannelDestroy(chid);
        print_line("supervisor_channel_closed after_guard_decision=1 before_terminal_reply=1 rc=%d\n", rc);
        if (rc != 0) _exit(1);
        chid = -1;
        race_state->channel_closed.store(1);
    }
}

void after_terminal(uint32_t seq, int reply_error) {
    if (!race_state) return;
    race_state->attempts[seq].fetch_add(1);
    race_state->errors[seq].store(reply_error);
}
}
#endif

int main(int argc, char** argv) {
#ifdef REGAIN_T16_PROBE
    if (argc == 2 && !std::strcmp(argv[1], "suite")) return run_race_suite(argv[0]);
#endif
    const struct { const char* name; Case scenario; } modes[] = {
        {"approve", Case::approve}, {"hang", Case::hang}, {"stale", Case::stale}, {"cancel", Case::cancel},
        {"disconnect", Case::disconnect}, {"unblock", Case::unblock}, {"priority", Case::priority},
#ifdef REGAIN_T16_PROBE
        {"deadline-before", Case::cancel_before}, {"deadline-at", Case::cancel_at}, {"late-proposal", Case::late},
        {"policy-crash", Case::crash}, {"race-hang", Case::race_hang}, {"stale-timer", Case::stale_timer},
        {"failed-delivery", Case::failed_delivery}, {"fresh-reuse", Case::fresh_reuse}
#endif
    };
    const auto* mode = std::find_if(std::begin(modes), std::end(modes), [=](const auto& entry) {
        return argc > 1 && !std::strcmp(entry.name, argv[1]);
    });
    if (mode == std::end(modes) || argc > 3 || (argc == 3 && std::strcmp(argv[2], "fixed"))) {
        std::fputs("usage: supervisor_probe approve|hang|stale|cancel|disconnect|unblock|priority [fixed]\n", stderr);
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);
    Trial trial{mode->scenario, argc == 3, 0};
#ifdef REGAIN_T16_PROBE
    if (is_race(trial.scenario)) {
        race_case = trial.scenario;
        void* page = mmap(nullptr, sizeof(RaceState), PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANON, -1, 0);
        if (page == MAP_FAILED) { std::perror("race shared memory"); return 1; }
        race_state = new (page) RaceState{};
        generation = race_case == Case::fresh_reuse ? 2 : 1;
    }
#endif
    if (trial.scenario == Case::priority) {
        sched_param param{};
        int scheduler = -1;
        if (pthread_getschedparam(pthread_self(), &scheduler, &param) != 0) return 1;
        const int minimum = sched_get_priority_min(scheduler);
        if (minimum == -1 || param.sched_priority - minimum < 2) {
            print_line("native_supervisor_probe=NOT_RUN assigned=%d scheduler_minimum=%d\n",
                        param.sched_priority, minimum);
            return 77;
        }
        trial.server_priority = param.sched_priority;
    }
    Pipes pipes{};
    for (auto& p : pipes) if (pipe(p.fds) == -1) { std::perror("pipe"); return 1; }
    pid_t children[3]{};
    for (int role = 0; role < 3; ++role) {
        children[role] = fork();
        if (children[role] < 0) { std::perror("fork"); break; }
        if (!children[role]) {
            if (role == 0) _exit(supervisor(pipes, trial));
#ifdef REGAIN_T16_PROBE
            if (race_state) _exit(role == 1 ? race_ingress(pipes, trial) : race_policy(pipes, trial));
#endif
            if (role == 1) _exit(ingress(pipes, trial));
            _exit(policy(pipes, trial));
        }
    }
    keep(pipes, {pipes[config].fds[1], pipes[channel].fds[0], pipes[ingress_start].fds[1], pipes[policy_start].fds[1]});
    const Identities ids{children[1], children[2]};
    Endpoint ep{};
    const bool started = children[0] > 0 && ids.ingress > 0 && ids.policy > 0 &&
        write_record(pipes[config].fds[1], ids) && read_record(pipes[channel].fds[0], ep) &&
        ep.pid == children[0] && write_record(pipes[ingress_start].fds[1], ep) && write_record(pipes[policy_start].fds[1], ep);
    print_line("case=%s fixed_priority=%d supervisor_pid=%d ingress_pid=%d policy_pid=%d budget_ns=%" PRIu64 "\n",
                argv[1], trial.fixed, static_cast<int>(ep.pid), static_cast<int>(ids.ingress), static_cast<int>(ids.policy), budget);
    bool passed = collect_children(children, started);
#ifdef REGAIN_T16_PROBE
    if (race_state) passed = verify_race() && passed;
#endif
    print_line("native_supervisor_probe=%s\n", passed ? "PASS" : "FAIL");
    return passed ? 0 : 1;
}
