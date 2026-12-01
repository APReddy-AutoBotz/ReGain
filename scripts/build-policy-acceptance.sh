#!/bin/sh
# Invoke from checkout root after sourcing the installed QNX 8 SDK environment.
set -eu
: "${QNX_HOST:?source qnxsdp-env.sh first}"
: "${QNX_TARGET:?source qnxsdp-env.sh first}"
build=build/qnx
compile() {
    q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror "$@"
}
set -x
case "$1" in
    phase)
        compile controller/qnx/policy_acceptance.cpp controller/core/policy.cpp \
            controller/qnx/observation_reader.cpp -o "$build/phase-acceptance"
        file "$build/phase-acceptance"
        sha256sum "$build/phase-acceptance" controller/qnx/policy_acceptance.cpp controller/core/policy.cpp \
            controller/qnx/observation_reader.cpp
        ;;
    bounds)
        compile controller/qnx/native_loop.cpp controller/qnx/observation_reader.cpp \
            controller/qnx/supervisor_service.cpp controller/supervision/guard.cpp controller/core/policy.cpp \
            controller/qnx/diag_snapshot.cpp controller/qnx/tcp_ingress.cpp controller/qnx/candidate_fault_fixture.cpp \
            -lsocket -Wl,--wrap=regain_propose -o "$build/regain-loop-bad-candidate"
        file "$build/regain-loop-bad-candidate"
        sha256sum "$build/regain-loop-bad-candidate" controller/qnx/native_loop.cpp controller/qnx/observation_reader.cpp \
            controller/qnx/supervisor_service.cpp controller/supervision/guard.cpp controller/core/policy.cpp \
            controller/qnx/candidate_fault_fixture.cpp
        ;;
    wire)
        compile controller/qnx/wire_acceptance.cpp -o "$build/wire-acceptance"
        file "$build/wire-acceptance"
        sha256sum "$build/wire-acceptance" controller/qnx/wire_acceptance.cpp
        ;;
    *) exit 2 ;;
esac
