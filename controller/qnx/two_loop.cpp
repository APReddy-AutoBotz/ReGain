// Preview launcher. One ingress, two separately bound policy children and one supervisor.
#include "two_service.h"
#include "observation_reader.h"
#include "policy_abilities.h"
#include "../core/policy.h"
#include <algorithm>
#include <array>
#include <cerrno>
#include <cmath>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <string_view>
#include <sys/neutrino.h>
#include <sys/wait.h>
#include <thread>
#include <unistd.h>

namespace {
using namespace regain::qnx;
using namespace regain::qnx::two;
struct Config {
    const char* session;
    const char* wire_arm;
    int arm[2]{};
    double weight=0;
    int priority=0;
    bool degraded=false, faults=false, trace=false, diagnostics=false;
};
enum class Fixture { none, wrong, duplicate, missing };
struct Work { GuestObservation sample; Fixture fixture; };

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

bool child_ok(pid_t pid) {
    int status = 0;
    pid_t result;
    do { result = waitpid(pid, &status, 0); } while (result == -1 && errno == EINTR);
    return result == pid && WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

Request message(Operation op,uint32_t seq=0) {
    Request m{}; m.version=abi; m.bytes=sizeof(m); m.operation=op; m.generation=1; m.seq=seq;
    return m;
}
int send_request(int coid,const Request& m,PairReply& reply) {
    if (TimerTimeout(CLOCK_MONOTONIC,_NTO_TIMEOUT_SEND|_NTO_TIMEOUT_REPLY,nullptr,&second,nullptr)==-1 ||
        MsgSend(coid,&m,sizeof(m),&reply,sizeof(reply))==-1) return errno;
    return reply.version==abi && reply.bytes==sizeof(reply) && reply.seq==m.seq ? 0 : EPROTO;
}
int bind(pid_t parent,int chid) {
    int coid=ConnectAttach(0,parent,chid,_NTO_SIDE_CHANNEL,0);
    if (coid==-1) return -1;
    PairReply ack{};
    int error=send_request(coid,message(Operation::bind),ack);
    if (!error && ack.status==RG_IGNORED) return coid;
    ConnectDetach(coid); errno=error?error:EPROTO; return -1;
}
int policy(pid_t parent,int chid,const Config& cfg,int side,int jobs,int ready) {
    restrict_policy_abilities();
    if (!configure_role(side?"right-policy":"left-policy",cfg.priority-2)) return 1;
    int coid=bind(parent,chid);
    if (coid==-1 || !write_all(ready,"P",1)) return 1;
    close(ready);
    PolicyState state{};
    Work w{};
    for (;;) {
        const Read got=read_exact(jobs,&w,sizeof(w));
        if (got==Read::eof) return 0;
        if (got!=Read::ok) return 1;
        WalkerCandidate proposal{};
        if (!regain_propose_side(&state,&w.sample.sensors,side,w.sample.left_resultant_n,cfg.arm[side],
                                 cfg.weight,0.8,0.01,&proposal)) return 1;
        auto m=message(Operation::propose,w.sample.seq);
        m.reserved=w.fixture==Fixture::wrong && !side ? 1 : side;
        m.ankle_ctrl=proposal.command;
        PairReply ack{};
        if (send_request(coid,m,ack) || ack.status!=RG_IGNORED) return 1;
        if (w.fixture==Fixture::duplicate && side==0) {
            if (send_request(coid,m,ack)==0) return 1;
            return 0;
        }
    }
}
void dispatch(int coid,std::array<int,2> jobs,const Work& w,int priority) {
    if (!configure_role("dispatch",priority,w.sample.seq==1)) return;
    for (int i=0;i<200;++i) {
        PairReply ack{};
        int err=send_request(coid,message(Operation::check_registered,w.sample.seq),ack);
        if (!err && ack.status==RG_REGISTERED) {
            for (int j=0;j<2;++j) {
                if (!(ack.mask & (1u<<j)) || (j==1 && w.fixture!=Fixture::none)) continue;
                write_all(jobs[j],&w,sizeof(w));
            }
            return;
        }
        if (err!=ESTALE) return;
        const timespec delay{0,1000000}; nanosleep(&delay,nullptr);
    }
}
bool decision(const Config& cfg,const GuestObservation& obs,const PairReply& r) {
    char parts[2][160]{};
    const char* reasons[]={"OK","TIMEOUT","IDENTITY","INVALID_OBS","BOUNDS","SLEW","UNAUTHORIZED",
                           "CANCELED","DISCONNECTED","OVERLAP","CLOCK","POLICY_BUDGET"};
    for (int i=0;i<2;++i) {
        const auto& d=r.joints[i];
        const char* status=d.status==RG_APPROVED?"APPROVED":d.status==RG_DEGRADED_APPROVED?"DEGRADED_APPROVED":
                           d.status==RG_STOP?"STOP":nullptr;
        if (!status || d.seq!=obs.seq || d.generation!=1 || d.reason>RG_POLICY_BUDGET ||
            d.decided_ns<d.received_ns || !std::isfinite(d.command)) return false;
        char cmd[48]="null";
        if (d.status!=RG_STOP) std::snprintf(cmd,sizeof(cmd),"%.17g",d.command);
        const int n=std::snprintf(parts[i],sizeof(parts[i]),
            R"({"status":"%s","command":%s,"reason":"%s"})",status,cmd,reasons[d.reason]);
        if (n<=0 || size_t(n)>=sizeof(parts[i])) return false;
    }
    char body[768];
    const int n=std::snprintf(body,sizeof(body),
        R"({"type":"DECISION","version":2,"generation":1,"session_id":"%s","seq":%u,"host_sent_monotonic_ns":"%s","received_ns":"%llu","decided_ns":"%llu","joints":{"left_ankle":%s,"right_ankle":%s}})",
        cfg.session,obs.seq,obs.host_token,static_cast<unsigned long long>(r.joints[0].received_ns),
        static_cast<unsigned long long>(std::max(r.joints[0].decided_ns,r.joints[1].decided_ns)),parts[0],parts[1]);
    return output_frame(body,n,sizeof(body));
}
bool fault(std::string_view body,const Config& cfg,pid_t parent,int chid,const std::array<pid_t,2>& workers,
           unsigned latched,Fixture& fixture) {
    const char* actions[]={"kill-left","kill-right","kill-both","hang-left","hang-right","hang-both",
                           "wrong-joint","duplicate","missing","restart-left","loss-ingress","loss-supervisor"};
    for (const char* action:actions) {
        char expected[128];
        std::snprintf(expected,sizeof(expected),R"({"type":"FAULT","action":"%s"})",action);
        if (body!=expected) continue;
        std::string_view name(action);
        if (name=="wrong-joint") fixture=Fixture::wrong;
        else if (name=="duplicate") fixture=Fixture::duplicate;
        else if (name=="missing") fixture=Fixture::missing;
        else if (name=="restart-left") {
            if (!(latched&1)) return false;
            const pid_t replacement=fork();
            if (!replacement) {
                close(STDIN_FILENO); close(STDOUT_FILENO);
                restrict_policy_abilities();
                _exit(bind(parent,chid)==-1 && errno==EPERM ? 0 : 1);
            }
            if (replacement<0 || !child_ok(replacement)) return false;
            std::fprintf(stderr,"replacement pid=%d bind=EPERM leg=left\n",int(replacement));
        } else if (name=="loss-ingress") { _exit(1); }
        else if (name=="loss-supervisor") { kill(parent,SIGKILL); return false; }
        else {
            const auto pos=name.find('-');
            const auto leg=name.substr(pos+1);
            for (int i=0;i<2;++i)
                if (leg=="both" || leg==(i?"right":"left"))
                    if (kill(workers[i],name.substr(0,pos)=="kill"?SIGKILL:SIGSTOP)==-1) return false;
        }
        char ack[192];
        const int n=std::snprintf(ack,sizeof(ack),R"({"type":"FAULT_ACK","action":"%s","session_id":"%s"})",action,cfg.session);
        return output_frame(ack,n,sizeof(ack));
    }
    return false;
}
int ingress(pid_t parent,int chid,const Config& cfg,const std::array<pid_t,2>& workers,
            std::array<int,2> jobs,int ready) {
    if (!configure_role("ingress",cfg.priority-1)) return 1;
    const int coid=bind(parent,chid);
    char marks[2]{};
    if (coid==-1 || read_exact(ready,marks,2)!=Read::ok || marks[0]!='P' || marks[1]!='P') return 1;
    close(ready);
    char notice[224];
    int n=std::snprintf(notice,sizeof(notice),
        R"({"type":"READY","version":2,"generation":1,"session_id":"%s","arm":"%s","roles":"two-prosthesis"})",
        cfg.session,cfg.wire_arm);
    if (!output_frame(notice,n,sizeof(notice))) return 1;
    std::array<char,16384> body{};
    unsigned latched=0;
    Fixture fixture=Fixture::none;
    for (uint32_t seq=1; seq<=INT32_MAX;) {
        unsigned char prefix[4]{};
        const Read got=read_exact(STDIN_FILENO,prefix,4);
        if (got==Read::eof) {
            PairReply done{};
            return send_request(coid,message(Operation::stop,seq),done) || done.status!=RG_STOP;
        }
        if (got!=Read::ok) return 1;
        const uint32_t bytes=(uint32_t(prefix[0])<<24)|(uint32_t(prefix[1])<<16)|(uint32_t(prefix[2])<<8)|prefix[3];
        if (!bytes || bytes>body.size() || read_exact(STDIN_FILENO,body.data(),bytes)!=Read::ok) return 1;
        const std::string_view packet(body.data(),bytes);
        if (cfg.faults && packet.find(R"({"type":"FAULT",)")==0) {
            if (!fault(packet,cfg,parent,chid,workers,latched,fixture)) return 1;
            continue;
        }
        Work w{}; w.fixture=fixture; fixture=Fixture::none;
        if (!read_observation_body(body.data(),bytes,cfg.session,seq,w.sample)) return 1;
        auto m=message(Operation::register_observation,seq);
        m.valid=1; m.sim_time_s=w.sample.sim_time_s; m.pitch_rad=w.sample.sensors.pitch_rad; m.com_z_m=w.sample.com_z_m;
        std::thread jobs_thread;
        if (latched!=3) jobs_thread=std::thread(dispatch,coid,jobs,std::cref(w),cfg.priority-1);
        PairReply reply{};
        const int err=send_request(coid,m,reply);
        if (jobs_thread.joinable()) jobs_thread.join();
        if (err || !decision(cfg,w.sample,reply)) return 1;
        if (seq==1) std::fprintf(stderr,"service_decision seq=1 channel=fixed assigned=%d effective=%d\n",reply.assigned,reply.effective);
        for (int i=0;i<2;++i) {
            if (reply.joints[i].status==RG_STOP) return 0;
            if (reply.joints[i].status==RG_DEGRADED_APPROVED) latched|=(1u<<i);
        }
        ++seq;
    }
    return 1;
}
}
int main(int argc,char** argv) {
    if (argc<5 || argc>9 || !valid_session(argv[1])) return 2;
    Config cfg{argv[1],nullptr};
    std::string_view arm(argv[2]),direction(argv[3]);
    if (direction!="right-to-left" && direction!="left-to-right") return 2;
    if (!number(argv[4],cfg.weight)) return 2;
    const int destination=direction=="right-to-left"?0:1;
    if (arm=="L2") { cfg.arm[0]=cfg.arm[1]=Local; cfg.wire_arm="A"; }
    else if (arm=="X2") { cfg.arm[0]=cfg.arm[1]=BilateralAblation; cfg.arm[destination]=Bilateral; cfg.wire_arm="C"; }
    else if (arm=="X2-ablation") { cfg.arm[0]=cfg.arm[1]=BilateralAblation; cfg.wire_arm="C-ablation"; }
    else if (arm=="Passive") { cfg.arm[0]=cfg.arm[1]=Passive; cfg.wire_arm="passive"; }
    else return 2;
    for (int i=5;i<argc;++i) {
        std::string_view opt(argv[i]);
        if (opt=="degraded") cfg.degraded=true;
        else if (opt=="fault-panel") cfg.faults=true;
        else if (opt=="diag") cfg.diagnostics=true;
        else if (opt=="trace") cfg.trace=true;
        else return 2;
    }
    sched_param launch{};
    if (sched_getparam(0,&launch)==-1) return 1;
    cfg.priority=std::min(10,launch.sched_priority);
    if (cfg.priority-2<sched_get_priority_min(SCHED_FIFO) || !configure_role("supervisor",cfg.priority)) return 1;
    const pid_t parent=getpid();
    const int chid=ChannelCreate(_NTO_CHF_DISCONNECT|_NTO_CHF_UNBLOCK|_NTO_CHF_FIXED_PRIORITY);
    int jobs[2][2],ready[2];
    if (chid==-1 || pipe(jobs[0])==-1 || pipe(jobs[1])==-1 || pipe(ready)==-1) return 1;
    signal(SIGPIPE,SIG_IGN);
    alarm(120);
    std::array<pid_t,2> workers{};
    for (int i=0;i<2;++i) {
        workers[i]=fork();
        if (workers[i]==-1) { if (i) kill(workers[0],SIGKILL); return 1; }
        if (!workers[i]) {
            alarm(120); close(STDIN_FILENO); close(STDOUT_FILENO); close(ready[0]);
            close(jobs[1-i][0]); close(jobs[1-i][1]); close(jobs[i][1]);
            _exit(policy(parent,chid,cfg,i,jobs[i][0],ready[1]));
        }
    }
    const pid_t input=fork();
    if (!input) {
        alarm(120); close(ready[1]); close(jobs[0][0]); close(jobs[1][0]);
        _exit(ingress(parent,chid,cfg,workers,{jobs[0][1],jobs[1][1]},ready[0]));
    }
    close(STDIN_FILENO); close(STDOUT_FILENO); close(ready[0]); close(ready[1]);
    for (auto& ends:jobs) { close(ends[0]); close(ends[1]); }
    int err=input<0 ? errno : serve(chid,{input,workers,cfg.degraded,cfg.trace,cfg.diagnostics?cfg.session:nullptr});
    if (err && input>0) kill(input,SIGTERM);
    bool ok=input>0 && child_ok(input);
    for (pid_t worker:workers) {
        if (cfg.faults || err) kill(worker,SIGKILL);
        const bool exited=child_ok(worker);
        ok &= exited || cfg.faults;
    }
    if (err) std::fprintf(stderr,"pair service errno=%d\n",err);
    return err || !ok;
}
