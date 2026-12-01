#pragma once
// QNX-local, same-build ABI. Never send these records across the host socket.
#include <stdint.h>
#include <sys/types.h>
#include <type_traits>

namespace regain::qnx {
constexpr uint16_t local_abi_version = 2;
constexpr uint32_t no_policy_phase = UINT32_MAX;
enum class Operation : uint16_t { bind = 1, register_observation, check_registered, propose, cancel, stop };

struct Request {
    uint16_t version, bytes;
    Operation operation;
    uint16_t reserved;
    uint64_t generation;
    uint32_t seq, valid;
    double sim_time_s, pitch_rad, com_z_m, ankle_ctrl;
    uint32_t phase;
};

// RG_REGISTERED identifies a dispatch acknowledgement. Only the retained
// REGISTER sender may receive RG_APPROVED and forward its virtual command.
struct Reply {
    uint16_t version, bytes;
    uint32_t status;
    uint64_t generation;
    uint32_t seq, reason;
    uint64_t received_ns, decided_ns;
    double ankle_ctrl;
    int32_t assigned_priority, effective_priority;
    uint32_t phase;
};
static_assert(sizeof(Request) == 64 && std::is_trivially_copyable_v<Request>);
static_assert(sizeof(Reply) == 64 && std::is_trivially_copyable_v<Reply>);

// Supplied by the trusted local launcher from its own children and immutable
// session mapping. No message is permitted to select a role, PID or reset.
struct Session {
    pid_t ingress_pid, policy_pid;
    uint64_t generation, timeout_ns;
    double max_step;
    uint64_t policy_budget_ns = 0;
    const char* diagnostic_session = nullptr;
    bool trace = false;
};

int create_supervisor_channel(bool fixed_priority);
// Takes ownership of chid. Returns zero on requested STOP or an errno value.
int serve_supervisor(int chid, const Session& session, bool* degraded = nullptr);
}
