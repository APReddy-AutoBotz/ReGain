# Native QNX 8 process and IPC smoke

**QNX 8.0.0 guest IPC smoke passed on November 29 IST.** The cross-process request returned 43, and QNX returned ETIMEDOUT for the withheld reply, blocked send and empty receive. The program exited 0. [Native console transcript](../../evidence/g0-a/20261129-native/guest-probes-184302.txt) [Build transcript](../../evidence/g0-a/20261128-wsl-qemu/cross-build.txt) Use the licensed SDK and a booted x86_64 QNX 8 guest. The program reports the guest OS and machine, then exchanges a fixed synthetic native message across two guest processes. The host replay bridge and approved-command physics loop have separate acceptance tests. [Source](ipc_smoke.c)

## Build on the licensed Linux SDP host

Initialize the actual SDK environment, enter this repository and run the following in its shell. Capture the tool/version output and exit codes. Set `REGAIN_QCC_VARIANT` to the specific installed x86_64 C target reported by qcc. The colon expansion below stops the build if this variable is unset.

```sh
qcc --version
qcc -V
mkdir -p build/qnx
qcc -V"${REGAIN_QCC_VARIANT:?select an installed x86_64 C target}" -std=c11 -D_QNX_SOURCE -O2 -Wall -Wextra -o build/qnx/ipc_smoke controller/qnx/ipc_smoke.c
file build/qnx/ipc_smoke
```

The explicit QNX source feature macro exposes the QNX extensions under C11. Review both the selected architecture and the compiler exit before deployment. [QNX qcc documentation](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html)

## Run in the guest

Transfer only the built application to an approved private guest directory using the guest's configured deployment method. From that directory execute:

```sh
uname -srm
./ipc_smoke
echo "ipc_smoke exit=$?"
```

The parent creates a QNX channel. The child explicitly attaches to that parent channel using its PID and channel ID. The receive buffer accommodates both messages and pulses. The parent validates the kernel-supplied sending PID and the complete native request/reply lengths. The first request carries version 1, session 101, sequence 1 and sample 21. The parent computes 43 and returns it using MsgReply. [QNX channel creation](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html) · [Connection attachment](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/connectattach.html) · [MsgSend](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html) · [MsgReceive](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreceive.html) · [MsgReply](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreply.html)

For sequence 2 the server receives the request and withholds its reply. For sequence 3 it leaves the channel open with no receiving thread. The child arms a 250 ms timeout covering both SEND and REPLY for each request. After the child exits, the parent separately arms a 250 ms empty RECEIVE. The probe requires ETIMEDOUT in each of these three cases and records guest monotonic elapsed time. The original exchange has a 2 s budget, and each disposable process has a 15 s outer alarm. Channel flags are zero so the kernel can unblock the waiting child directly. The event-driven G2 supervisor needs separate unblock/cancellation handling and tests. [QNX timeout semantics](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html)

The child attempts SCHED_FIFO on itself at an equal or lower assigned priority. Record the result or errno along with the parent’s priority before receiving, the sender’s priority reported by QNX and the parent’s effective priority after receiving. A scheduling permission denial is a measured capability limitation. IPC success is scored independently. An observed priority at one exchange is insufficient to characterize priority inversion, starvation or bounded service during load. If ChannelCreate reports EPERM, record the public-channel ability limitation for this cross-process probe and the actual guest security context. [QNX scheduling query](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_getparam.html) · [QNX scheduling change](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_setscheduler.html)

## Optional native trace

Inspect `command -v tracelogger` and `id -u` in the guest. For an authorized privileged guest session with instrumented kernel and a fresh, owner-writable local capture path, start `tracelogger -s 3 -f "$REGAIN_TRACE_PATH"` in one guest terminal and run the smoke in another while capture is active. Record the actual tracer exit, bytes captured and a decoded view of the process events before asserting that the exchange appears in the trace. Keep captures private pending review for unrelated process metadata. A missing command, privilege or instrumented-kernel error belongs in the T14 evidence. [QNX tracelogger guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html)
