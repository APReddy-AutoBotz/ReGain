/* Simulation-only native QNX 8 feasibility probe. No network or device I/O. */
#include <sys/neutrino.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <errno.h>
#include <inttypes.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>

struct sample {
    uint32_t version, session, sequence, value;
};
_Static_assert(sizeof(struct sample) == 16, "unexpected native sample layout");

static const uint64_t normal_wait_ns = UINT64_C(2000000000);
static const uint64_t timeout_ns = UINT64_C(250000000);

static int clock_ns(uint64_t *value) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) == -1) {
        perror("clock_gettime");
        return -1;
    }
    *value = (uint64_t)now.tv_sec * UINT64_C(1000000000) + (uint64_t)now.tv_nsec;
    return 0;
}

static int arm_timeout(uint32_t states, uint64_t ns) {
    if (TimerTimeout(CLOCK_MONOTONIC, states, NULL, &ns, NULL) == -1) {
        perror("TimerTimeout");
        return -1;
    }
    return 0;
}

static void priority_snapshot(const char *stage) {
    struct sched_param p = {0};
    const int scheduler = sched_getscheduler(0);
    if (scheduler == -1 || sched_getparam(0, &p) == -1) {
        perror("read scheduling parameters");
        return;
    }
    printf("%s policy=%d base=%d effective=%d\n", stage, scheduler,
           p.sched_priority, p.sched_curpriority);
}

static void probe_client_fifo(void) {
    struct sched_param p = {0};
    const int minimum = sched_get_priority_min(SCHED_FIFO);
    if (minimum == -1 || sched_getparam(0, &p) == -1) {
        perror("read FIFO range or client priority");
        return;
    }
    /* Ephemeral child only. Do not raise priority or request extra abilities. */
    if (p.sched_priority > minimum) --p.sched_priority;
    if (sched_setscheduler(0, SCHED_FIFO, &p) == -1) {
        printf("client_fifo_probe requested_priority=%d errno=%d\n", p.sched_priority, errno);
    } else {
        printf("client_fifo_probe requested_priority=%d result=accepted\n", p.sched_priority);
    }
    priority_snapshot("client_before_send");
}

static int exchange(int connection, uint32_t sequence) {
    const uint64_t ns = sequence == 1 ? normal_wait_ns : timeout_ns;
    const struct sample request = {1, 101, sequence, 21};
    struct sample reply = {0};
    uint64_t start, finish;
    if (clock_ns(&start) || arm_timeout(_NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, ns)) return -1;
    const long status = MsgSend(connection, &request, sizeof(request), &reply, sizeof(reply));
    const int error = status == -1 ? errno : 0;
    if (clock_ns(&finish)) return -1;
    printf("client sequence=%" PRIu32 " status=%ld errno=%d budget_ns=%" PRIu64
           " elapsed_ns=%" PRIu64 " reply_value=%" PRIu32 "\n",
           sequence, status, error, ns, finish - start, reply.value);
    if (sequence == 1) {
        return status == 0 && reply.version == 1 && reply.session == request.session &&
               reply.sequence == sequence && reply.value == 43 ? 0 : -1;
    }
    return status == -1 && error == ETIMEDOUT ? 0 : -1;
}

static int client(pid_t server, int channel) {
    const int connection = ConnectAttach(0, server, channel, _NTO_SIDE_CHANNEL, 0);
    if (connection == -1) { perror("ConnectAttach"); return 1; }
    probe_client_fifo();
    const int failed = exchange(connection, 1) || exchange(connection, 2) || exchange(connection, 3);
    if (ConnectDetach(connection) == -1) { perror("ConnectDetach"); return 1; }
    return failed;
}

union incoming {
    struct sample sample;
    struct _pulse pulse;
};

static int receive_from_child(int channel, pid_t child, uint32_t sequence) {
    union incoming msg = {0};
    struct _msg_info info = {0};
    if (arm_timeout(_NTO_TIMEOUT_RECEIVE, normal_wait_ns)) return -1;
    const rcvid_t id = MsgReceive(channel, &msg, sizeof(msg), &info);
    if (id == -1) { perror("MsgReceive"); return -1; }
    if (id == 0) { fputs("unexpected pulse\n", stderr); return -1; }
    if (info.pid != child || info.msglen != (ssize_t)sizeof(struct sample) ||
        info.srcmsglen != (ssize_t)sizeof(struct sample) || info.dstmsglen != (ssize_t)sizeof(struct sample) ||
        msg.sample.version != 1 || msg.sample.session != 101 || msg.sample.sequence != sequence ||
        msg.sample.value != 21) {
        if (MsgError(id, EINVAL) == -1) perror("MsgError");
        fputs("invalid native request\n", stderr);
        return -1;
    }
    if (sequence == 2) {
        /* Leave the request pending. The child must time out in REPLY without
           any server action. Never reuse its receive ID after cancellation. */
        puts("server received sequence=2 withholding_reply=1");
        return 0;
    }
    priority_snapshot("server_after_receive");
    printf("server sender_priority=%d\n", (int)info.priority);
    struct sample reply = msg.sample;
    reply.value = 2 * msg.sample.value + 1;
    if (MsgReply(id, 0, &reply, sizeof(reply)) == -1) { perror("MsgReply"); return -1; }
    return 0;
}

static int empty_receive(int channel) {
    union incoming msg;
    uint64_t start, finish;
    if (clock_ns(&start) || arm_timeout(_NTO_TIMEOUT_RECEIVE, timeout_ns)) return -1;
    const rcvid_t id = MsgReceive(channel, &msg, sizeof(msg), NULL);
    const int error = id == -1 ? errno : 0;
    if (clock_ns(&finish)) return -1;
    printf("empty_receive errno=%d budget_ns=%" PRIu64 " elapsed_ns=%" PRIu64 "\n",
           error, timeout_ns, finish - start);
    return id == -1 && error == ETIMEDOUT ? 0 : -1;
}

int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    struct utsname os;
    if (uname(&os) == -1) { perror("uname"); return 1; }
    printf("guest=%s release=%s machine=%s clock=CLOCK_MONOTONIC\n", os.sysname, os.release, os.machine);
    priority_snapshot("server_before_receive");
    /* Public in the QNX channel namespace so the separate process can attach.
       No name service entry, socket or unblock-pulse policy is installed. */
    const int channel = ChannelCreate(0);
    if (channel == -1) { perror("ChannelCreate"); return 1; }
    const pid_t server = getpid();
    const pid_t child = fork();
    if (child == -1) { perror("fork"); ChannelDestroy(channel); return 1; }
    /* Independent process-level hang limit for this disposable probe. */
    alarm(15);
    if (child == 0) _exit(client(server, channel));
    int failed = receive_from_child(channel, child, 1) || receive_from_child(channel, child, 2);
    /* No receiver now: request 3 must time out in SEND. Leave the channel
       alive until the child observes both failure modes. */
    int status = 0;
    if (waitpid(child, &status, 0) == -1) { perror("waitpid"); failed = 1; }
    if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) failed = 1;
    if (!failed && empty_receive(channel) != 0) failed = 1;
    if (ChannelDestroy(channel) == -1) { perror("ChannelDestroy"); failed = 1; }
    printf("ipc_smoke=%s\n", failed ? "FAIL" : "PASS");
    return failed;
}
