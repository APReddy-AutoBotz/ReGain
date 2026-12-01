#!/bin/sh
# Run from the repository root after sourcing the licensed SDP environment.
set -eu
: "${QNX_HOST:?Source the installed qnxsdp-env.sh before building}"
: "${QNX_TARGET:?Missing QNX target sysroot}"

build=build/qnx
mkdir -p "$build"
python3 -m protocol.replay header "$build/replay_fixture.h"

compile_c() {
    qcc -Vgcc_ntox86_64 -std=c11 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror "$@"
}
compile_cpp() {
    q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror "$@"
}

compile_c controller/qnx/hello.c -o "$build/hello"
compile_c controller/qnx/ipc_smoke.c -o "$build/ipc_smoke"
compile_c -I"$build" controller/qnx/replay.c -o "$build/regain-replay"
compile_cpp -c controller/core/policy.cpp -o "$build/policy.o"
compile_cpp -c controller/supervision/guard.cpp -o "$build/guard.o"
compile_cpp -c controller/qnx/supervisor_service.cpp -o "$build/supervisor_service.o"
compile_cpp -c controller/qnx/diag_snapshot.cpp -o "$build/diag_snapshot.o"
compile_cpp controller/qnx/regain_diag.cpp controller/qnx/diag_snapshot.cpp -o "$build/regain-diag"
compile_cpp controller/qnx/supervisor_probe.cpp "$build/supervisor_service.o" "$build/diag_snapshot.o" "$build/guard.o" \
    -o "$build/supervisor_probe"
compile_cpp controller/qnx/native_loop.cpp controller/qnx/observation_reader.cpp \
    controller/qnx/tcp_ingress.cpp "$build/supervisor_service.o" "$build/diag_snapshot.o" "$build/guard.o" "$build/policy.o" -lsocket -o "$build/regain-loop"
file "$build/hello" "$build/ipc_smoke" "$build/regain-replay" "$build/supervisor_probe" "$build/regain-loop"
