#!/bin/sh
# Run at the checkout root after sourcing qnxsdp-env.sh.
set -eu
: "${QNX_TARGET:?source the QNX SDP environment}"
out=build/least-privilege/t36
mkdir -p "$out"
compile() { q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror -I. "$@"; }
probe=evidence/least-privilege/20261205-t36/probe.cpp
compile "$probe" controller/qnx/native_loop.cpp controller/qnx/observation_reader.cpp \
    controller/qnx/tcp_ingress.cpp controller/qnx/supervisor_service.cpp controller/qnx/diag_snapshot.cpp \
    controller/supervision/guard.cpp controller/core/policy.cpp -Wl,--wrap=regain_propose \
    -lsocket -o "$out/regain-loop"
compile -DT36_PAIR "$probe" controller/qnx/two_loop.cpp controller/qnx/two_service.cpp \
    controller/qnx/observation_reader.cpp controller/qnx/diag_snapshot.cpp controller/core/policy.cpp \
    controller/supervision/guard.cpp -Wl,--wrap=regain_propose_side -o "$out/regain-two-loop"
sha256sum "$out/regain-loop" "$out/regain-two-loop"
