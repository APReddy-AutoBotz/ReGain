#pragma once
#include "supervisor_service.h"
#include "../supervision/guard.h"
#include <array>

namespace regain::qnx::two {
constexpr uint16_t abi = 3;
constexpr uint64_t watchdog_ns = 250000000;
constexpr uint64_t budget_ns = 50000000;
constexpr uint64_t second = 1000000000;

// Request.reserved selects the proposed joint only on a policy proposal.
// The kernel sender identity independently determines which joint is permitted.
struct PairReply {
    uint16_t version = abi, bytes = sizeof(PairReply);
    uint32_t seq = 0, status = RG_IGNORED, mask = 0;
    std::array<rg_decision, 2> joints{};
    int32_t assigned = 0, effective = 0;
};
static_assert(std::is_trivially_copyable_v<PairReply> && sizeof(PairReply) <= 128);
struct Session {
    pid_t ingress;
    std::array<pid_t,2> policies;
    bool degraded, trace;
    const char* diagnostic_name;
};
int serve(int chid, const Session& session);
}
