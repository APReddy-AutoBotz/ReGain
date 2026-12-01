#!/bin/sh
# Build only the separate two-prosthesis preview executables.
set -eu
: "${QNX_HOST:?Source the installed QNX SDP environment}"
: "${QNX_TARGET:?Missing QNX target sysroot}"
mkdir -p build/qnx
compile() {
    q++ -Vgcc_ntox86_64_cxx -std=c++17 -D_QNX_SOURCE -O2 -Wall -Wextra -Werror "$@"
}
compile controller/qnx/two_loop.cpp controller/qnx/two_service.cpp controller/qnx/observation_reader.cpp \
    controller/qnx/diag_snapshot.cpp controller/core/policy.cpp controller/supervision/guard.cpp -o build/qnx/regain-two-loop
compile controller/qnx/regain_pair_diag.cpp controller/qnx/diag_snapshot.cpp -o build/qnx/regain-two-diag
file build/qnx/regain-two-loop build/qnx/regain-two-diag
