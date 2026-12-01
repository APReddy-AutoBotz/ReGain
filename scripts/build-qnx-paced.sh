#!/bin/sh
# Test-only G3 build. None of the production objects are overwritten.
set -eu
: "${QNX_TARGET:?source the licensed SDK environment}"
dst=build/qnx/g3-paced
mkdir -p "$dst"
cxx() { q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror "$@"; }
cxx -Dmain=regain_paced_entry -Dread_observation_body=paced_decode -Dregain_propose=paced_propose -DMsgSend=paced_send -c controller/qnx/native_loop.cpp -o "$dst/loop.o"
cxx -Drg_guard_dispatch=paced_guard -c controller/qnx/supervisor_service.cpp -o "$dst/supervisor.o"
cxx controller/qnx/paced_instrumentation.cpp controller/qnx/tcp_ingress.cpp controller/qnx/diag_snapshot.cpp controller/qnx/observation_reader.cpp controller/core/policy.cpp controller/supervision/guard.cpp "$dst/loop.o" "$dst/supervisor.o" -lsocket -o build/qnx/regain-loop-paced
sha256sum build/qnx/regain-loop-paced
