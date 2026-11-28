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

namespace {
using namespace regain::qnx;
constexpr uint64_t generation = 1, budget = 500000000, client_budget = 5000000000;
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
enum class Case { approve, hang, stale, cancel, disconnect, unblock, priority };
struct Trial { Case scenario; bool fixed; int server_priority; };

bool expects_approval(Case c) {
    return c == Case::approve || c == Case::stale || c == Case::priority;
}

int expected_service_errno(Case c) {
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
    r.version = 1;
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
    if (reply.version != 1 || reply.bytes != sizeof(reply) || reply.generation != generation ||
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
            print_line("ingress pid=%d seq=1 registered_before_dispatch=1\n", static_cast<int>(getpid()));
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
                pid = 0;
                if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) ok = false;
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

int main(int argc, char** argv) {
    const struct { const char* name; Case scenario; } modes[] = {
        {"approve", Case::approve}, {"hang", Case::hang}, {"stale", Case::stale}, {"cancel", Case::cancel},
        {"disconnect", Case::disconnect}, {"unblock", Case::unblock}, {"priority", Case::priority}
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
    const bool passed = collect_children(children, started);
    print_line("native_supervisor_probe=%s\n", passed ? "PASS" : "FAIL");
    return passed ? 0 : 1;
}
