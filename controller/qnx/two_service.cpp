#include "two_service.h"
#include "diag_snapshot.h"
#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <sched.h>
#include <sys/neutrino.h>
#include <sys/trace.h>
#include <unistd.h>

namespace regain::qnx::two {
namespace {
uint64_t timestamp() {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC,&t) == -1) return 0;
    return uint64_t(t.tv_sec)*second + uint64_t(t.tv_nsec);
}

struct Server {
    int chid;
    const Session& cfg;
    int scoids[3] = {-1,-1,-1};
    rg_guard_state guard[2]{};
    SnapshotWriter snapshot[2]{};
    rcvid_t pending = 0;
    _msg_info owner{};
    PairReply reply{};
    uint32_t seq = 0;
    uint64_t received = 0;
    bool released = false, finished = false;
    int self = -1;
    timer_t timer{};
    bool timer_created = false;

    ~Server() {
        if (timer_created) timer_delete(timer);
        if (self != -1) ConnectDetach(self);
        ChannelDestroy(chid);
    }
    int initialize() {
        for (int i=0; i<2; ++i) {
            if (!rg_guard_reset(&guard[i],1,watchdog_ns,1,2+i,0.02) ||
                (cfg.degraded && !rg_guard_set_policy_budget(&guard[i],budget_ns))) return EINVAL;
            if (cfg.diagnostic_name) {
                char name[72];
                const int n = std::snprintf(name,sizeof(name),"%s-%s",cfg.diagnostic_name,i?"right":"left");
                if (n<0 || n>64 || !snapshot[i].open(name)) return errno ? errno : EINVAL;
            }
        }
        self = ConnectAttach(0,0,chid,_NTO_SIDE_CHANNEL,0);
        if (self == -1) return errno;
        sched_param p{};
        if (SchedGet(0,0,&p)==-1) return errno;
        sigevent wake{};
        SIGEV_PULSE_INIT(&wake,self,p.sched_priority,_PULSE_CODE_MINAVAIL,0);
        if (timer_create(CLOCK_MONOTONIC,&wake,&timer)==-1) return errno;
        timer_created = true;
        return 0;
    }
    rg_decision dispatch(int i, uint32_t kind, uint64_t peer, uint64_t now, const Request* m=nullptr) {
        rg_event e{};
        e.kind=kind; e.peer=peer; e.now_ns=now; e.generation=1; e.seq=m?m->seq:guard[i].seq;
        if (m) {
            e.valid=m->valid; e.sim_time_s=m->sim_time_s; e.pitch_rad=m->pitch_rad;
            e.com_z_m=m->com_z_m; e.command=m->ankle_ctrl;
        }
        rg_decision d{};
        const bool was_degraded=guard[i].degraded_reason!=0;
        rg_guard_dispatch(&guard[i],&e,&d);
        if (cfg.trace && !was_degraded && guard[i].degraded_reason)
            trace_logf(1,"ReGain two degraded leg=%d seq=%u reason=%u",i,seq,guard[i].degraded_reason);
        return d;
    }
    int verify_owner() {
        _msg_info live{};
        if (MsgInfo(pending,&live)==-1 || live.pid!=owner.pid || live.tid!=owner.tid ||
            live.scoid!=owner.scoid || live.coid!=owner.coid || live.chid!=owner.chid) {
            pending=0; return ECANCELED;
        }
        if (live.flags & _NTO_MI_UNBLOCK_REQ) {
            MsgError(pending,ECANCELED); pending=0; return ECANCELED;
        }
        return 0;
    }
    int stop(uint32_t reason, uint64_t now) {
        finished=true;
        if (!pending) return 0;
        for (auto& d : reply.joints) {
            d={}; d.generation=1; d.seq=seq; d.received_ns=received; d.decided_ns=now;
            d.status=RG_STOP; d.reason=reason;
        }
        return deliver(now);
    }
    int deliver(uint64_t now) {
        if (int e=verify_owner()) return e;
        sched_param p{};
        if (SchedGet(0,0,&p)==-1) return errno;
        reply.assigned=p.sched_priority; reply.effective=p.sched_curpriority;
        reply.seq=seq;
        const rcvid_t id=pending;
        pending=0;
        if (MsgReply(id,0,&reply,sizeof(reply))==-1) return errno;
        for (int i=0;i<2;++i)
            snapshot[i].publish(1,seq,reply.joints[i].status,reply.joints[i].reason,reply.assigned,reply.effective,now);
        if (cfg.trace && (seq==40 || seq==41))
            trace_logf(2,"ReGain two pair seq=%u left=%u right=%u",seq,reply.joints[0].status,reply.joints[1].status);
        return 0;
    }
    int collect(int i, const rg_decision& d, uint64_t now) {
        if (d.status==RG_IGNORED || d.status==RG_REGISTERED) return 0;
        if (d.status!=RG_APPROVED && d.status!=RG_DEGRADED_APPROVED) return stop(d.reason,now);
        reply.joints[i]=d;
        return 0;
    }
    int settle(uint64_t now) {
        if (!pending) return 0;
        if (now<received || now-received>=watchdog_ns) return stop(RG_TIMEOUT,now);
        if (reply.joints[0].status && reply.joints[1].status) return deliver(now);
        return 0;
    }
    int check_time(uint64_t now) {
        if (!pending) return 0;
        if (int e=verify_owner()) return e;
        for (int i=0; i<2 && pending; ++i)
            if (int e=collect(i,dispatch(i,RG_TIMER,1,now),now)) return e;
        return settle(now);
    }
    int ack(rcvid_t id, uint32_t number, uint32_t status, uint32_t mask=0) {
        PairReply a{}; a.seq=number; a.status=status; a.mask=mask;
        return MsgReply(id,0,&a,sizeof(a))==-1 ? errno : 0;
    }
    int reject(rcvid_t id, int err) {
        return MsgError(id,err)==-1 ? errno : 0;
    }
    int handle(rcvid_t id, const _msg_info& info, const Request& m, uint64_t now) {
        const int role=info.pid==cfg.ingress ? 0 : info.pid==cfg.policies[0] ? 1 : info.pid==cfg.policies[1] ? 2 : -1;
        if (role<0 || (scoids[role]!=-1 && scoids[role]!=info.scoid)) return reject(id,EPERM);
        if (info.srcmsglen!=sizeof(m) || info.msglen!=sizeof(m) || info.dstmsglen!=sizeof(PairReply) ||
            m.version!=abi || m.bytes!=sizeof(m) || m.generation!=1) return reject(id,EPROTO);
        if (m.operation==Operation::bind && m.seq==0 && !m.reserved && scoids[role]==-1) {
            if (role && guard[role-1].degraded_reason) return reject(id,EPERM);
            scoids[role]=info.scoid;
            std::fprintf(stderr,"bound role=%d pid=%d scoid=%d\n",role,int(info.pid),int(info.scoid));
            return ack(id,0,RG_IGNORED);
        }
        if (scoids[role]!=info.scoid) return reject(id,EPERM);
        if (m.operation==Operation::stop && !role) {
            const int e=stop(RG_DISCONNECTED,now);
            return e ? e : ack(id,m.seq,RG_STOP);
        }
        if (m.operation==Operation::register_observation && role==0 && !m.reserved) {
            if (pending) { reject(id,EBUSY); return stop(RG_OVERLAP,now); }
            pending=id; owner=info; received=now; seq=m.seq; reply={}; released=false;
            for (int i=0;i<2 && pending;++i) {
                if (rg_guard_stopped(&guard[i])) return stop(RG_DISCONNECTED,now);
                if (int e=collect(i,dispatch(i,RG_REGISTER,1,now,&m),now)) return e;
            }
            if (int e=settle(now)) return e;
            if (!pending) return 0;
            const uint64_t end=now+(cfg.degraded?budget_ns:watchdog_ns);
            itimerspec alarm{};
            alarm.it_value={time_t(end/second),long(end%second)};
            return timer_settime(timer,TIMER_ABSTIME,&alarm,nullptr)==-1 ? errno : 0;
        }
        if (!pending || m.seq!=seq) return reject(id,ESTALE);
        if (m.operation==Operation::check_registered && role==0 && !m.reserved) {
            released=true;
            const unsigned mask=(guard[0].pending?1u:0u)|(guard[1].pending?2u:0u);
            return ack(id,m.seq,RG_REGISTERED,mask);
        }
        if (m.operation==Operation::propose && role>0 && released) {
            const int leg=role-1;
            if (info.flags & _NTO_MI_UNBLOCK_REQ) { reject(id,ECANCELED); return stop(RG_CANCELED,now); }
            if (m.reserved!=leg || reply.joints[leg].status) {
                reject(id,EPERM); return stop(m.reserved!=leg ? RG_UNAUTHORIZED : RG_OVERLAP,now);
            }
            const int e=collect(leg,dispatch(leg,RG_PROPOSE,role+1,now,&m),now);
            if (e) { reject(id,e); return e; }
            const int done=settle(now);
            return done ? done : ack(id,m.seq,RG_IGNORED);
        }
        return reject(id,EPERM);
    }
    int disconnect(int scoid, uint64_t now) {
        if (scoid==scoids[0]) { finished=true; return stop(RG_DISCONNECTED,now); }
        for (int i=0;i<2;++i) {
            if (scoid!=scoids[i+1]) continue;
            scoids[i+1]=-1;
            const auto d=dispatch(i,RG_DISCONNECT,i+2,now);
            if (!cfg.degraded && pending) return stop(RG_DISCONNECTED,now);
            if (pending) {
                if (int e=collect(i,d,now)) return e;
                return settle(now);
            }
        }
        return 0;
    }
};
}

int serve(int chid, const Session& cfg) {
    Server s{chid,cfg};
    if (int e=s.initialize()) return e;
    while (!s.finished) {
        union { Request msg; _pulse pulse; } data{};
        _msg_info info{};
        if (s.pending) {
            const uint64_t deadline=s.received+(cfg.degraded?budget_ns:watchdog_ns);
            if (TimerTimeout(CLOCK_MONOTONIC,TIMER_ABSTIME|_NTO_TIMEOUT_RECEIVE,nullptr,&deadline,nullptr)==-1) return errno;
        }
        const rcvid_t id=MsgReceive(chid,&data,sizeof(data),&info);
        const int err=id==-1?errno:0;
        const uint64_t now=timestamp();
        if (!now) return EIO;
        // Ingress termination has precedence over any due degraded approvals.
        if (id==0 && data.pulse.code==_PULSE_CODE_DISCONNECT && data.pulse.scoid==s.scoids[0]) {
            s.disconnect(data.pulse.scoid,now); ConnectDetach(data.pulse.scoid); break;
        }
        if (int e=s.check_time(now)) return e;
        if (id>0) {
            if (s.finished) { MsgError(id,ECANCELED); break; }
            const uint64_t decision_time=timestamp();
            if (!decision_time) return EIO;
            if (int e=s.handle(id,info,data.msg,decision_time)) return e;
        } else if (!id && data.pulse.code==_PULSE_CODE_DISCONNECT) {
            const int e=s.disconnect(data.pulse.scoid,now);
            ConnectDetach(data.pulse.scoid);
            if (e) return e;
        } else if (id==-1 && err!=ETIMEDOUT && err!=EINTR) return err;
    }
    return 0;
}
}
