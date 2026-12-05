// Lockstep simulation experiment over a dedicated, pinned SSH session.
// Only the ingress process owns the host stream. The supervisor owns approvals.
#include "observation_reader.h"
#include "policy_abilities.h"
#include "supervisor_service.h"
#include "../core/policy.h"
#include "../supervision/guard.h"

#include <algorithm>
#include <array>
#include <cerrno>
#include <charconv>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <functional>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <string_view>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <thread>
#include <unistd.h>

bool open_tcp_ingress();
namespace {
using namespace regain::qnx;
constexpr uint64_t watchdog_ns = 250000000;
constexpr uint64_t ipc_budget_ns = 1000000000;
constexpr uint64_t generation = 1;
constexpr double period_s = 0.01;
constexpr unsigned session_seconds = 45; // Disposable lockstep process lifetime.
constexpr const char* arms[] = {"A", "B", "C", "C-ablation", "phase", "passive"};

struct Config {
    const char* session;
    int arm;
    double weight, envelope;
    bool once = false;
    int supervisor_priority = 0;
    bool tcp = false, fault_panel = false, diagnostics = false, trace = false;
    uint64_t policy_budget_ns = 0;
};
struct Work { uint32_t seq; WalkerSensors sensors; };

// No role requests a priority above the launcher's assigned level or 10.
bool configure_role(const char* role, int level, bool report = true) {
    sched_param requested{};
    requested.sched_priority = level;
    const int set_error = pthread_setschedparam(pthread_self(), SCHED_FIFO, &requested);
    sched_param actual{};
    int scheduler = -1;
    const int get_error = pthread_getschedparam(pthread_self(), &scheduler, &actual);
    const bool ok = !set_error && !get_error && scheduler == SCHED_FIFO &&
                    actual.sched_priority == level && actual.sched_curpriority == level;
    if (report || !ok) {
        char row[192];
        const int n = std::snprintf(row, sizeof(row),
            "role=%s fifo=%d scheduler=%d requested=%d assigned=%d effective=%d set_error=%d get_error=%d\n",
            role, SCHED_FIFO, scheduler, level, actual.sched_priority, actual.sched_curpriority, set_error, get_error);
        if (n > 0 && static_cast<size_t>(n) < sizeof(row)) (void)write(STDERR_FILENO, row, static_cast<size_t>(n));
    }
    return ok;
}

bool valid_session(std::string_view s) {
    return !s.empty() && s.size() <= 64 &&
        s.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-") == s.npos;
}

bool number(const char* s, double& out) {
    char* end = nullptr;
    errno = 0;
    out = std::strtod(s, &end);
    return end != s && *end == '\0' && !errno && std::isfinite(out) && out > 0;
}

enum class Read { ok, eof, failed };
Read read_exact(int fd, void* buffer, size_t n) {
    auto* dst = static_cast<unsigned char*>(buffer);
    for (size_t used = 0; used < n;) {
        const auto count = read(fd, dst + used, n - used);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return count == 0 && used == 0 ? Read::eof : Read::failed;
        used += static_cast<size_t>(count);
    }
    return Read::ok;
}

bool write_all(int fd, const void* buffer, size_t n) {
    const auto* src = static_cast<const unsigned char*>(buffer);
    for (size_t used = 0; used < n;) {
        const auto count = write(fd, src + used, n - used);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return false;
        used += static_cast<size_t>(count);
    }
    return true;
}

bool output_frame(const char* body, int length, size_t capacity) {
    if (length <= 0 || static_cast<size_t>(length) >= capacity || length > 16384) return false;
    const unsigned char prefix[] = {0, 0, static_cast<unsigned char>(length >> 8),
                                    static_cast<unsigned char>(length)};
    return write_all(STDOUT_FILENO, prefix, sizeof(prefix)) &&
           write_all(STDOUT_FILENO, body, static_cast<size_t>(length));
}

Request message(Operation op, uint32_t seq = 0) {
    Request m{};
    m.version = local_abi_version;
    m.bytes = sizeof(m);
    m.operation = op;
    m.generation = generation;
    m.seq = seq;
    return m;
}

int send_request(int coid, const Request& m, Reply& r) {
    if (TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY,
                     nullptr, &ipc_budget_ns, nullptr) == -1) return errno;
    if (MsgSend(coid, &m, sizeof(m), &r, sizeof(r)) == -1) return errno;
    return r.version == local_abi_version && r.bytes == sizeof(r) && r.seq == m.seq &&
        r.generation == m.generation ? 0 : EPROTO;
}

int bind_peer(pid_t server, int chid) {
    const int coid = ConnectAttach(0, server, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) return -1;
    Reply reply{};
    const int err = send_request(coid, message(Operation::bind), reply);
    if (!err && reply.status == RG_IGNORED) return coid;
    ConnectDetach(coid);
    errno = err ? err : EPROTO;
    return -1;
}

int policy(pid_t parent, int chid, const Config& cfg, int jobs, int ready) {
    restrict_policy_abilities();
    if (!configure_role("policy", cfg.supervisor_priority - 2)) return 1;
    const int coid = bind_peer(parent, chid);
    if (coid == -1 || !write_all(ready, "P", 1)) return 1;
    close(ready);
    PolicyState state{};
    Work work{};
    for (;;) {
        const auto read = read_exact(jobs, &work, sizeof(work));
        if (read == Read::eof) return 0;
        if (read != Read::ok) return 1;
        WalkerCandidate proposal{};
        if (!regain_propose(&state, &work.sensors, cfg.arm, cfg.weight, cfg.envelope, period_s, &proposal))
            return 1;
        auto m = message(Operation::propose, work.seq);
        m.ankle_ctrl = proposal.command;
        m.phase = static_cast<uint32_t>(proposal.phase);
        Reply ack{};
        if (send_request(coid, m, ack) || ack.status != RG_IGNORED) return 1;
    }
}

void dispatch(int coid, int jobs, const Work& work, int priority) {
    if (!configure_role("dispatch", priority, work.seq == 1)) return;
    // Registration blocks its sending thread. This thread must receive a
    // positive supervisor acknowledgement before releasing work to the policy.
    for (int attempt = 0; attempt < 200; ++attempt) {
        Reply ack{};
        const int err = send_request(coid, message(Operation::check_registered, work.seq), ack);
        if (!err && ack.status == RG_REGISTERED) {
            write_all(jobs, &work, sizeof(work)); // Loss of worker triggers the supervisor watchdog.
            return;
        }
        if (err != ESTALE) return;
        const timespec interval{0, 1000000};
        nanosleep(&interval, nullptr);
    }
}

bool emit_decision(const Config& cfg, const GuestObservation& sample, const Reply& r) {
    const char* status = r.status == RG_APPROVED ? "APPROVED" : r.status == RG_STOP ? "STOP" :
                         r.status == RG_REJECTED ? "REJECTED" :
                         r.status == RG_DEGRADED_APPROVED ? "DEGRADED_APPROVED" : nullptr;
    if (!status || r.reason > RG_POLICY_BUDGET || r.decided_ns < r.received_ns) return false;
    const char* reasons[] = {"OK","TIMEOUT","IDENTITY","INVALID_OBS","BOUNDS","SLEW",
                             "UNAUTHORIZED","CANCELED","DISCONNECTED","OVERLAP","CLOCK","POLICY_BUDGET"};
    char command[64] = "null";
    if (r.status == RG_APPROVED || r.status == RG_DEGRADED_APPROVED) {
        if (!std::isfinite(r.ankle_ctrl)) return false;
        std::snprintf(command, sizeof(command), "%.17g", r.ankle_ctrl);
    }
    char body[768];
    constexpr const char* phases[] = {"unknown", "right-support", "double-support", "left-support"};
    const bool from_policy = r.phase != no_policy_phase;
    const char* phase = from_policy && r.phase <= LeftSupport ? phases[r.phase] : "unknown";
    const int n = std::snprintf(body, sizeof(body),
        "{\"type\":\"DECISION\",\"version\":1,\"generation\":1,\"session_id\":\"%s\","
        "\"seq\":%" PRIu32 ",\"host_sent_monotonic_ns\":\"%s\",\"status\":\"%s\","
        "\"ankle_ctrl\":%s,\"phase\":\"%s\",\"phase_source\":\"%s\",\"reason\":\"%s\","
        "\"received_ns\":\"%" PRIu64 "\",\"decided_ns\":\"%" PRIu64 "\"}",
        cfg.session, sample.seq, sample.host_token, status, command, phase, from_policy ? "policy" : "none", reasons[r.reason],
        r.received_ns, r.decided_ns);
    return output_frame(body, n, sizeof(body));
}

bool child_ok(pid_t pid);

bool fault_action(std::string_view frame, pid_t worker, pid_t parent, int chid, const Config& cfg, bool degraded) {
    const char* action = nullptr;
    if (frame == R"({"type":"FAULT","action":"kill"})" && kill(worker, SIGKILL) == 0) action = "kill";
    if (frame == R"({"type":"FAULT","action":"hang"})" && kill(worker, SIGSTOP) == 0) action = "hang";
    if (frame == R"({"type":"FAULT","action":"restart"})" && degraded) {
        const pid_t replacement = fork();
        if (replacement == 0) {
            // Start a new policy process. Its new PID must be refused at bind.
            close(STDIN_FILENO); close(STDOUT_FILENO);
            _exit(policy(parent, chid, cfg, -1, -1) == 1 && errno == EPERM ? 0 : 1);
        }
        if (replacement > 0 && child_ok(replacement)) action = "restart";
    }
    if (!action) return false;
    char receipt[192];
    const int n = std::snprintf(receipt, sizeof(receipt),
        R"({"type":"FAULT_ACK","action":"%s","session_id":"%s"})", action, cfg.session);
    return output_frame(receipt, n, sizeof(receipt));
}

int ingress(pid_t parent, pid_t worker, int chid, const Config& cfg, int jobs, int ready) {
    if (!configure_role("ingress", cfg.supervisor_priority - 1)) return 1;
    char mark = 0;
    const int coid = bind_peer(parent, chid);
    if (coid == -1 || read_exact(ready, &mark, 1) != Read::ok || mark != 'P') return 1;
    close(ready);
    char notice[192];
    if (cfg.tcp && !open_tcp_ingress()) return 1;
    int n = std::snprintf(notice, sizeof(notice),
        "{\"type\":\"READY\",\"version\":1,\"session_id\":\"%s\",\"generation\":1,\"arm\":\"%s\"}",
        cfg.session, arms[cfg.arm]);
    if (!output_frame(notice, n, sizeof(notice))) return 1;
    std::array<char, 16384> body;
    bool degraded = false;
    for (uint32_t seq = 1; seq <= INT32_MAX;) {
        unsigned char prefix[4];
        const Read got = read_exact(STDIN_FILENO, prefix, sizeof(prefix));
        if (got == Read::eof) {
            Reply done{};
            return send_request(coid, message(Operation::stop, seq), done) || done.status != RG_STOP;
        }
        if (got != Read::ok) { std::fputs("incomplete observation prefix\n", stderr); return 1; }
        const uint32_t bytes = (uint32_t(prefix[0]) << 24) | (uint32_t(prefix[1]) << 16) |
                               (uint32_t(prefix[2]) << 8) | prefix[3];
        if (!bytes || bytes > body.size() || read_exact(STDIN_FILENO, body.data(), bytes) != Read::ok) {
            std::fputs("invalid observation frame length or truncated body\n", stderr);
            return 1;
        }
        std::string_view frame(body.data(), bytes);
        if (cfg.fault_panel && frame.find(R"({"type":"FAULT",)") == 0) {
            if (!fault_action(frame, worker, parent, chid, cfg, degraded)) return 1;
            continue;
        }
        GuestObservation sample{};
        if (!read_observation_body(body.data(), bytes, cfg.session, seq, sample)) return 1;
        auto m = message(Operation::register_observation, seq);
        m.valid = 1;
        m.sim_time_s = sample.sim_time_s;
        m.pitch_rad = sample.sensors.pitch_rad;
        m.com_z_m = sample.com_z_m;
        const Work work{seq, sample.sensors};
        Reply decision{};
        std::thread other;
        if (!degraded) other = std::thread(dispatch, coid, jobs, std::cref(work), cfg.supervisor_priority - 1);
        const int err = send_request(coid, m, decision);
        if (other.joinable()) other.join();
        if (!err && seq == 1) {
            std::fprintf(stderr, "service_decision seq=1 channel=fixed assigned=%d effective=%d\n",
                         decision.assigned_priority, decision.effective_priority);
        }
        if (err || !emit_decision(cfg, sample, decision)) return 1;
        degraded = decision.status == RG_DEGRADED_APPROVED;
        if (!degraded && decision.status != RG_APPROVED) return 1;
        if (cfg.once) {
            Reply done{};
            return send_request(coid, message(Operation::stop, seq + 1), done) || done.status != RG_STOP;
        }
        ++seq;
    }
    return 1;
}

bool child_ok(pid_t pid) {
    int status = 0;
    pid_t result;
    do { result = waitpid(pid, &status, 0); } while (result == -1 && errno == EINTR);
    return result == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0;
}
} // namespace

int main(int argc, char** argv) {
    if (argc < 5 || argc > 11 || !valid_session(argv[1])) return 2;
    Config cfg{argv[1], -1, 0, 0};
    for (int i = 5; i < argc; ++i) {
        const std::string_view opt(argv[i]);
        if (opt == "once" && !cfg.once) cfg.once = true;
        else if (opt == "tcp" && !cfg.tcp) cfg.tcp = true;
        else if (opt == "fault-panel" && !cfg.fault_panel) cfg.fault_panel = true;
        else if (opt == "diag" && !cfg.diagnostics) cfg.diagnostics = true;
        else if (opt == "trace" && !cfg.trace) cfg.trace = true;
        else if (opt.substr(0, 7) == "budget=" && !cfg.policy_budget_ns) {
            unsigned ms = 0;
            const auto end = opt.data() + opt.size();
            auto parsed = std::from_chars(opt.data() + 7, end, ms);
            if (parsed.ec != std::errc{} || parsed.ptr != end || !ms || ms >= 250) return 2;
            cfg.policy_budget_ns = uint64_t(ms) * 1000000;
        } else return 2;
    }
    for (int i = Local; i <= Passive; ++i) if (std::strcmp(arms[i], argv[2]) == 0) cfg.arm = i;
    if (cfg.arm < 0 || !number(argv[3], cfg.weight) || !number(argv[4], cfg.envelope) || cfg.envelope > 2)
        return 2;
    const pid_t parent = getpid();
    sched_param launch{};
    if (sched_getparam(0, &launch) == -1) { perror("launch scheduling"); return 1; }
    cfg.supervisor_priority = std::min(10, launch.sched_priority);
    const int minimum = sched_get_priority_min(SCHED_FIFO);
    if (minimum == -1 || cfg.supervisor_priority - 2 < minimum ||
        !configure_role("supervisor", cfg.supervisor_priority)) return 1;
    // Preserve the watchdog's priority while serving lower-priority callers.
    const int chid = create_supervisor_channel(true);
    int jobs[2], ready[2];
    if (chid == -1 || pipe(jobs) == -1 || pipe(ready) == -1) { perror("native loop setup"); return 1; }
    signal(SIGPIPE, SIG_IGN);
    alarm(session_seconds);
    const pid_t worker = fork();
    if (worker == -1) { perror("policy fork"); return 1; }
    if (worker == 0) {
        alarm(session_seconds);
        close(STDIN_FILENO); close(STDOUT_FILENO); close(jobs[1]); close(ready[0]);
        _exit(policy(parent, chid, cfg, jobs[0], ready[1]));
    }
    const pid_t input = fork();
    if (input == -1) {
        kill(worker, SIGTERM);
        child_ok(worker);
        return 1;
    }
    if (input == 0) {
        alarm(session_seconds);
        close(jobs[0]); close(ready[1]);
        _exit(ingress(parent, worker, chid, cfg, jobs[1], ready[0]));
    }
    close(STDIN_FILENO); close(STDOUT_FILENO);
    close(jobs[0]); close(jobs[1]); close(ready[0]); close(ready[1]);
    const Session session{input, worker, generation, watchdog_ns, 2.0 * period_s, cfg.policy_budget_ns,
                          cfg.diagnostics ? cfg.session : nullptr, cfg.trace};
    bool degraded = false;
    const int error = serve_supervisor(chid, session, &degraded);
    const bool ingress_ok = child_ok(input);
    if (degraded || (cfg.fault_panel && !ingress_ok)) kill(worker, SIGKILL); // Our unreaped child, including SIGSTOP.
    const bool worker_ok = child_ok(worker);
    if (error) std::fprintf(stderr, "supervisor errno=%d\n", error);
    return error || !ingress_ok || (!worker_ok && !degraded);
}
