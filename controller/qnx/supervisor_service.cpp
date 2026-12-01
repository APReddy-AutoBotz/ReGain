// Target process behavior and fault acceptance are tracked in supervisor_service.md.
#if !defined(__QNXNTO__)
#error "Build the native supervisor only with the installed QNX target SDK."
#endif
#include "supervisor_service.h"
#include "diag_snapshot.h"
#ifdef REGAIN_T16_PROBE
#include "supervisor_race_hooks.h"
#endif
#include "../supervision/guard.h"

#include <cerrno>
#include <csignal>
#include <cstring>
#include <ctime>
#include <sched.h>
#include <sys/neutrino.h>
#include <sys/trace.h>
#include <unistd.h>

namespace regain::qnx {
namespace {
constexpr int wake_pulse = _PULSE_CODE_MINAVAIL;
constexpr uint64_t one_second = 1000000000;

struct Peer {
    pid_t pid;
    int scoid = -1;
    uint64_t token;
};

struct Held {
    rcvid_t id = 0;
    _msg_info identity{};
    bool released = false;
};

struct Server {
    int chid;
    const Session& session;
    Peer ingress, policy;
    rg_guard_state guard{};
    Held held{};
    int self_connection = -1;
    timer_t timer{};
    bool has_timer = false;
    SnapshotWriter diagnostics{};

    ~Server() {
        // An exceptional exit destroys the channel, waking blocked senders.
        if (has_timer) timer_delete(timer);
        if (self_connection != -1) ConnectDetach(self_connection);
        if (chid != -1) ChannelDestroy(chid);
    }

    rg_decision event(uint32_t kind, uint64_t peer, uint64_t now, const Request* msg = nullptr) {
        rg_event e{};
        e.kind = kind;
        e.peer = peer;
        e.now_ns = now;
        e.generation = session.generation;
        e.seq = msg ? msg->seq : guard.seq;
        if (msg) {
            e.valid = msg->valid;
            e.sim_time_s = msg->sim_time_s;
            e.pitch_rad = msg->pitch_rad;
            e.com_z_m = msg->com_z_m;
            e.command = msg->ankle_ctrl;
        }
        rg_decision outcome{};
        const auto previous_reason = guard.degraded_reason;
        rg_guard_dispatch(&guard, &e, &outcome);
        if (session.trace && !previous_reason && guard.degraded_reason)
            trace_logf(1, "ReGain entered DEGRADED last_seq=%u reason=%u", guard.seq, guard.degraded_reason);
        return outcome;
    }

    Peer* peer_for(pid_t pid) {
        if (pid == ingress.pid) return &ingress;
        if (pid == policy.pid) return &policy;
        return nullptr;
    }

    int send_reply(rcvid_t id, const rg_decision& d, uint32_t phase = no_policy_phase) {
        sched_param scheduling{};
        if (SchedGet(0, 0, &scheduling) == -1) {
            int failure = errno;
            MsgError(id, failure);
            return failure;
        }
        Reply reply{};
        reply.version = local_abi_version;
        reply.phase = phase;
        reply.bytes = sizeof(reply);
        reply.status = d.status;
        reply.generation = d.generation;
        reply.seq = d.seq;
        reply.reason = d.reason;
        reply.received_ns = d.received_ns;
        reply.decided_ns = d.decided_ns;
        reply.ankle_ctrl = d.command;
        reply.assigned_priority = scheduling.sched_priority;
        reply.effective_priority = scheduling.sched_curpriority;
        if (MsgReply(id, 0, &reply, sizeof(reply)) == -1) return errno;
        if (session.trace && d.decided_ns && (d.seq == 40 || d.seq == 41))
            trace_logf(2, "ReGain delivered seq=%u status=%u supervisor=%d", d.seq, d.status, int(getpid()));
        if (session.diagnostic_session && d.decided_ns) {
            diagnostics.publish(d.generation, d.seq, d.status, d.reason, reply.assigned_priority,
                                reply.effective_priority, d.decided_ns);
        }
        return 0;
    }

    int settle(const rg_decision& outcome, uint32_t phase = no_policy_phase) {
        if (!held.id || outcome.status == RG_IGNORED || outcome.status == RG_REGISTERED) return 0;
        rcvid_t id = held.id;
        held = {}; // Consume this receive ID before the sole terminal delivery attempt.
#ifdef REGAIN_T16_PROBE
        race::before_terminal(chid, outcome.seq, outcome.status, outcome.reason);
#endif
        const int result = send_reply(id, outcome, phase);
#ifdef REGAIN_T16_PROBE
        race::after_terminal(outcome.seq, result);
#endif
        return result;
    }

    int ack(rcvid_t id, uint32_t seq, uint32_t status) {
        rg_decision d{};
        d.status = status;
        d.generation = session.generation;
        d.seq = seq;
        return send_reply(id, d);
    }

    int check_pending(uint64_t now, bool ingress_ending) {
        if (!held.id) return 0;
        _msg_info live{};
        const auto& saved = held.identity;
        if (MsgInfo(held.id, &live) == -1 || live.pid != saved.pid || live.tid != saved.tid ||
            live.scoid != saved.scoid || live.coid != saved.coid || live.chid != saved.chid) {
            event(RG_CANCEL, ingress.token, now);
            held = {};
            return ECANCELED;
        }
        if (live.flags & _NTO_MI_UNBLOCK_REQ) {
            event(RG_CANCEL, ingress.token, now);
            rcvid_t id = held.id;
            held = {};
            // Explicit ECANCELED also works when a queued unblock pulse has
            // not arrived yet. MsgError(-1) is specific to handling that pulse.
            MsgError(id, ECANCELED);
            return ECANCELED;
        }
        if (ingress_ending) return 0;
        const auto d = event(RG_TIMER, ingress.token, now);
        const int err = settle(d);
        if (err) return err;
        return d.status == RG_STOP ? ETIMEDOUT : 0;
    }

    int receive_message(rcvid_t id, const _msg_info& info, const Request& m, uint64_t now) {
        Peer* peer = peer_for(info.pid);
        if (!peer || (peer->scoid != -1 && peer->scoid != info.scoid)) {
            MsgError(id, EPERM);
            return 0;
        }
        if (info.srcmsglen != sizeof(Request) || info.msglen != sizeof(Request) ||
            info.dstmsglen != sizeof(Reply) || m.version != local_abi_version || m.bytes != sizeof(Request) || m.reserved) {
            MsgError(id, EPROTO);
            return EPROTO;
        }
        if (m.generation != session.generation) {
            MsgError(id, ESTALE);
            return 0;
        }
        if (m.operation == Operation::bind && m.seq == 0) {
            if (peer == &policy && guard.degraded_reason) { MsgError(id, EPERM); return 0; }
            peer->scoid = info.scoid;
            return ack(id, 0, RG_IGNORED);
        }
        if (peer->scoid == -1 || ingress.scoid == -1 || (policy.scoid == -1 && !guard.degraded_reason)) {
            MsgError(id, ENOTCONN);
            return 0;
        }
        if (m.operation == Operation::stop && peer == &ingress) {
            const int err = settle(event(RG_DISCONNECT, ingress.token, now));
            if (err) { MsgError(id, err); return err; }
            return ack(id, m.seq, RG_STOP);
        }
        if (m.operation == Operation::register_observation && peer == &ingress) {
            if (session.trace && m.seq == 40)
                trace_logf(3, "ReGain register seq=40 ingress=%d supervisor=%d", int(info.pid), int(getpid()));
            if (held.id) { MsgError(id, EBUSY); return EPROTO; }
            const auto d = event(RG_REGISTER, ingress.token, now, &m);
            if (d.status != RG_REGISTERED) {
                const int err = send_reply(id, d);
                if (d.status == RG_DEGRADED_APPROVED) return err;
                return err ? err : EPROTO;
            }
            held = {id, info, false};
            const uint64_t deadline = now + (session.policy_budget_ns ? session.policy_budget_ns : session.timeout_ns);
            if (deadline < now) return EOVERFLOW;
            itimerspec alarm{};
            alarm.it_value.tv_sec = static_cast<time_t>(deadline / one_second);
            alarm.it_value.tv_nsec = static_cast<long>(deadline % one_second);
#ifdef REGAIN_T16_PROBE
            race::before_arm(m.seq, deadline, info.tid);
#endif
            return timer_settime(timer, TIMER_ABSTIME, &alarm, nullptr) == -1 ? errno : 0;
        }
        if (guard.degraded_reason) { MsgError(id, ECANCELED); return 0; }
        if (!held.id || m.seq != guard.seq) { MsgError(id, ESTALE); return 0; }
        if (m.operation == Operation::check_registered && peer == &ingress) {
            const int err = ack(id, m.seq, RG_REGISTERED);
            held.released = !err;
            return err;
        }
        if (m.operation == Operation::cancel && peer == &ingress) {
            const int err = settle(event(RG_CANCEL, ingress.token, now, &m));
            if (err) { MsgError(id, err); return err; }
            const int acknowledged = ack(id, m.seq, RG_STOP);
            return acknowledged ? acknowledged : ECANCELED;
        }
        if (m.operation == Operation::propose && peer == &policy && held.released) {
            if (session.trace && m.seq == 40)
                trace_logf(4, "ReGain propose seq=40 policy=%d supervisor=%d", int(info.pid), int(getpid()));
            if (info.flags & _NTO_MI_UNBLOCK_REQ) { MsgError(id, ECANCELED); return ECANCELED; }
            const auto d = event(RG_PROPOSE, policy.token, now, &m);
            const int err = settle(d, d.status == RG_DEGRADED_APPROVED ? no_policy_phase : m.phase);
            if (err) { MsgError(id, err); return err; }
            // A proposal sender never receives an apply-capable result.
            const int acknowledged = ack(id, m.seq, RG_IGNORED);
            if (acknowledged) return acknowledged;
            if (d.status == RG_STOP) return ETIMEDOUT;
            return d.status == RG_APPROVED || d.status == RG_DEGRADED_APPROVED ? 0 : EDOM;
        }
        MsgError(id, EPERM);
        return 0;
    }
};

int monotonic(uint64_t& ns) {
    timespec now{};
    if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) return errno ? errno : EIO;
    ns = static_cast<uint64_t>(now.tv_sec) * one_second + static_cast<uint64_t>(now.tv_nsec);
    return 0;
}
} // namespace

int create_supervisor_channel(bool fixed_priority) {
    unsigned flags = _NTO_CHF_DISCONNECT | _NTO_CHF_UNBLOCK;
    if (fixed_priority) flags |= _NTO_CHF_FIXED_PRIORITY;
    return ChannelCreate(flags);
}

int serve_supervisor(int chid, const Session& cfg, bool* degraded) {
    if (chid < 0) return EINVAL;
    Server s{chid, cfg, {cfg.ingress_pid, -1, 1}, {cfg.policy_pid, -1, 2}};
    if (cfg.ingress_pid <= 0 || cfg.policy_pid <= 0 || cfg.ingress_pid == cfg.policy_pid ||
        (cfg.policy_budget_ns && cfg.policy_budget_ns >= cfg.timeout_ns) ||
        !rg_guard_reset(&s.guard, cfg.generation, cfg.timeout_ns, s.ingress.token, s.policy.token, cfg.max_step))
        return EINVAL;
    if (cfg.policy_budget_ns && !rg_guard_set_policy_budget(&s.guard, cfg.policy_budget_ns)) return EINVAL;
    if (cfg.diagnostic_session && !s.diagnostics.open(cfg.diagnostic_session)) return errno ? errno : EIO;
    s.self_connection = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (s.self_connection == -1) return errno;
    sched_param priority{};
    if (SchedGet(0, 0, &priority) == -1) return errno;
    sigevent wake{};
    SIGEV_PULSE_INIT(&wake, s.self_connection, priority.sched_priority, wake_pulse, 0);
    if (timer_create(CLOCK_MONOTONIC, &wake, &s.timer) == -1) return errno;
    s.has_timer = true;

    int failure = 0;
    while (!failure && !rg_guard_stopped(&s.guard)) {
        alignas(Request) unsigned char buffer[sizeof(Request) > sizeof(_pulse) ? sizeof(Request) : sizeof(_pulse)]{};
        _msg_info info{};
        if (s.held.id) {
            const uint64_t deadline = s.guard.received_ns + (cfg.policy_budget_ns ? cfg.policy_budget_ns : cfg.timeout_ns);
            if (TimerTimeout(CLOCK_MONOTONIC, TIMER_ABSTIME | _NTO_TIMEOUT_RECEIVE,
                             nullptr, &deadline, nullptr) == -1) { failure = errno; break; }
        }
        const rcvid_t id = MsgReceive(chid, buffer, sizeof(buffer), &info);
        const int receive_error = id == -1 ? errno : 0;
        uint64_t now = 0;
        failure = monotonic(now);
        bool ingress_ending = false;
        if (id == 0) {
            _pulse pending{};
            std::memcpy(&pending, buffer, sizeof(pending));
            if (cfg.trace && pending.code == wake_pulse)
                trace_logf(5, "ReGain deadline pulse last_seq=%u pending=%d", s.guard.seq, int(s.held.id != 0));
            ingress_ending = pending.code == _PULSE_CODE_DISCONNECT && pending.scoid == s.ingress.scoid;
        } else if (id > 0 && info.pid == s.ingress.pid && info.scoid == s.ingress.scoid) {
            Request next{};
            std::memcpy(&next, buffer, sizeof(next));
            ingress_ending = next.operation == Operation::stop || next.operation == Operation::cancel;
        }
        if (!failure) failure = s.check_pending(now, ingress_ending);
        if (failure || rg_guard_stopped(&s.guard)) {
            if (id > 0) MsgError(id, ECANCELED);
            break;
        }
        if (id == -1) {
            if (receive_error != ETIMEDOUT && receive_error != EINTR) failure = receive_error;
        } else if (id == 0) {
            _pulse p{};
            std::memcpy(&p, buffer, sizeof(p));
#ifdef REGAIN_T16_PROBE
            if (p.code == wake_pulse) race::timer_received(s.held.id ? s.guard.seq : 0, now);
#endif
            // Every pulse above checked the actual outstanding receive ID and
            // absolute deadline; a stale timer/unblock carries no authority.
            if (p.code == _PULSE_CODE_DISCONNECT) {
                if (p.scoid == s.ingress.scoid || p.scoid == s.policy.scoid) {
                    const uint64_t peer = p.scoid == s.ingress.scoid ? s.ingress.token : s.policy.token;
                    failure = s.settle(s.event(RG_DISCONNECT, peer, now));
                    if (peer == s.policy.token && cfg.policy_budget_ns) s.policy.scoid = -1;
                    else if (!failure) failure = ENOTCONN;
                }
                ConnectDetach(p.scoid);
            }
        } else {
            Request request{};
            std::memcpy(&request, buffer, sizeof(request));
            // Charge validation / pending-owner checks to elapsed guest time.
            uint64_t decision_ns = 0;
            failure = monotonic(decision_ns);
            if (!failure) failure = s.receive_message(id, info, request,
                request.operation == Operation::register_observation ? now : decision_ns);
            else MsgError(id, failure);
        }
    }
    if (s.held.id) {
        uint64_t now = s.guard.received_ns;
        monotonic(now);
        const int cleanup = s.settle(s.event(RG_DISCONNECT, s.ingress.token, now));
        if (!failure) failure = cleanup;
    }
    if (degraded) *degraded = s.guard.degraded_reason != 0;
    return failure;
}
}
