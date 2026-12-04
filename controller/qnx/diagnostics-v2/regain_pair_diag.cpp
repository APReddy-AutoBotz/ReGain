#include "../diag_snapshot.h"
#include "../../supervision/guard.h"
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <sys/dcmd_all.h>
#include <sys/neutrino.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <cinttypes>
#include <cstdio>
#include <cstring>
#include <devctl.h>
#include <fcntl.h>
#include <grp.h>
#include <pwd.h>
#include <sched.h>
#include <time.h>
#include <unistd.h>

namespace {
using namespace regain::qnx;
constexpr char path[] = "/dev/regain/status";
constexpr uint64_t freshness_limit_ns = 500'000'000;
const char* session;
struct Reader { iofunc_ocb_t* ocb{}; char text[512]{}; size_t length{}; };
std::array<Reader, 32> readers{};

int open_status(resmgr_context_t* c, io_open_t* m, iofunc_attr_t* attr, void* extra) {
    if (m->connect.ioflag & (_IO_FLAG_WR | O_TRUNC | O_CREAT)) return EROFS;
    return iofunc_open_default(c, m, attr, extra);
}
int read_status(resmgr_context_t* c, io_read_t* m, iofunc_ocb_t* ocb) {
    int error = iofunc_read_verify(c, m, ocb, nullptr);
    if (error) return error;
    if ((m->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) return ENOSYS;
    auto find = [](iofunc_ocb_t* key) {
        return std::find_if(readers.begin(), readers.end(), [key](const Reader& r){return r.ocb == key;});
    };
    auto reader = find(ocb);
    if (reader == readers.end()) {
        reader = find(nullptr);
        if (reader == readers.end()) return EMFILE;
    }
    if (!reader->ocb || ocb->offset == 0) {
        // Both pages belong to this session. Only expose a common, committed cycle.
        Values v[2]{};
        for (int i=0;i<2;++i) {
            char key[72];
            const int n=std::snprintf(key,sizeof(key),"%s-%s",session,i?"right":"left");
            if (n<=0 || n>64) return EINVAL;
            if ((error=read_snapshot(key,v[i]))) return error;
        }
        timespec now{};
        if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) return errno;
        const uint64_t now_ns = uint64_t(now.tv_sec) * 1'000'000'000 + uint64_t(now.tv_nsec);
        for (const auto& leg : v)
            if (!leg[GuestTime] || leg[GuestTime] > now_ns) return EAGAIN;
        const uint64_t left_age_ns = now_ns - v[0][GuestTime];
        const uint64_t right_age_ns = now_ns - v[1][GuestTime];
        int n;
        if (left_age_ns > freshness_limit_ns || right_age_ns > freshness_limit_ns) {
            // A supervisor can exit between publications. A stale pair has no current cycle.
            n = std::snprintf(reader->text, sizeof(reader->text),
                "session=%s state=STALE left_age_ns=%" PRIu64 " right_age_ns=%" PRIu64 "\n",
                session, left_age_ns, right_age_ns);
        } else {
            if (v[0][Generation] != v[1][Generation] || v[0][Sequence] != v[1][Sequence]) return EAGAIN;
            auto state = [](const Values& leg) {
                return leg[State] == RG_APPROVED ? "ACTIVE" :
                       leg[State] == RG_DEGRADED_APPROVED ? "DEGRADED" : "STOP";
            };
            n = std::snprintf(reader->text, sizeof(reader->text),
                "session=%s generation=%" PRIu64 " seq=%" PRIu64 " left_state=%s left_reason=%" PRIu64
                " right_state=%s right_reason=%" PRIu64 "\n", session, v[0][Generation], v[0][Sequence],
                state(v[0]), v[0][Reason], state(v[1]), v[1][Reason]);
        }
        if (n < 0 || size_t(n) >= sizeof(reader->text)) return EOVERFLOW;
        reader->ocb = ocb; reader->length = n;
    }
    if (ocb->offset < 0) return EINVAL;
    const size_t offset = std::min(size_t(ocb->offset), reader->length);
    const size_t n = std::min(size_t(_IO_READ_GET_NBYTES(m)), reader->length - offset);
    if (n && resmgr_msgwrite(c, reader->text + offset, n, 0) < 0) return errno;
    ocb->offset += n;
    _IO_SET_READ_NBYTES(c, n);
    return _RESMGR_NPARTS(0);
}
int close_reader(resmgr_context_t* c, void* m, iofunc_ocb_t* ocb) {
    for (auto& r : readers) if (r.ocb == ocb) r.ocb = nullptr;
    return iofunc_close_ocb_default(c, m, ocb);
}
template <class M> int refuse(resmgr_context_t*, M*, iofunc_ocb_t*) { return EROFS; }

int access_test() {
    int fd = open(path, O_RDONLY);
    if (fd < 0) { std::perror("open status"); return 1; }
    int flags = 0;
    const int ctl = devctl(fd, DCMD_ALL_GETFLAGS, &flags, sizeof(flags), nullptr);
    const bool truncated = ftruncate(fd, 0) == 0;
    const bool wrote = write(fd, "x", 1) >= 0;
    close(fd);
    const int writable = open(path, O_WRONLY);
    const int trunc = open(path, O_RDONLY | O_TRUNC);
    std::printf("write=%d ftruncate=%d open_write=%d open_truncate=%d devctl_error=%d\n",
                wrote, truncated, writable >= 0, trunc >= 0, ctl);
    if (writable >= 0) close(writable);
    if (trunc >= 0) close(trunc);
    return wrote || truncated || writable >= 0 || trunc >= 0 || !ctl;
}
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    if (!std::strcmp(argv[1], "--test-access")) return access_test();
    const bool probe = !std::strcmp(argv[1], "--probe");
    session = probe ? "probe" : argv[1];
    char name[96];
    if (!regain::qnx::snapshot_name(session, name)) return 2;
    sched_param priority{};
    priority.sched_priority = 4;
    if (sched_setscheduler(0, SCHED_FIFO, &priority) < 0) { std::perror("diag scheduling"); return 1; }
    auto* dispatch = dispatch_create();
    if (!dispatch) { std::perror("diag dispatch"); return 1; }
    iofunc_attr_t attr{};
    resmgr_connect_funcs_t connect{};
    resmgr_io_funcs_t io{};
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &connect, _RESMGR_IO_NFUNCS, &io);
    connect.open = open_status;
    io.read = read_status;
    io.close_ocb = close_reader;
    io.write = refuse; io.space = refuse; io.devctl = refuse;
    io.chmod = refuse; io.chown = refuse; io.utime = refuse;
    iofunc_attr_init(&attr, S_IFCHR | 0444, nullptr, nullptr);
    if (resmgr_attach(dispatch, nullptr, path, _FTYPE_ANY, 0, &connect, &io, &attr) == -1) {
        std::perror("resmgr_attach /dev/regain/status"); return 1;
    }
    if (geteuid() == 0) {
        const passwd* user = getpwnam("qnxuser");
        if (!user || setgroups(0, nullptr) || setgid(user->pw_gid) || setuid(user->pw_uid)) {
            std::perror("drop diagnostic process privileges"); return 1;
        }
    }
    std::printf("registered /dev/regain/status pid=%d uid=%d\n", int(getpid()), int(geteuid())); std::fflush(stdout);
    if (probe) return 0;
    auto* context = dispatch_context_alloc(dispatch);
    while (context && (context = dispatch_block(context))) dispatch_handler(context);
    return 1;
}
