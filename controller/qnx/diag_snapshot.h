#pragma once
#include <array>
#include <atomic>
#include <cstdint>

namespace regain::qnx {
enum SnapshotField { Generation, Sequence, State, Reason, Approved, Fallback, Stopped,
                     Assigned, Effective, GuestTime, FieldCount };
using Values = std::array<uint64_t, FieldCount>;
struct Snapshot {
    std::atomic<uint64_t> revision{0};
    std::array<std::atomic<uint64_t>, FieldCount> words{};
};
static_assert(std::atomic<uint64_t>::is_always_lock_free);
static_assert(sizeof(Snapshot) == sizeof(uint64_t) * (FieldCount + 1));
bool snapshot_name(const char* session, char (&name)[96]);

class SnapshotWriter {
    Snapshot* page = nullptr;
    char name[96]{};
    Values values{};
public:
    bool open(const char* session);
    ~SnapshotWriter();
    void publish(uint64_t generation, uint32_t seq, uint32_t status, uint32_t reason,
                 int assigned, int effective, uint64_t now);
};
int read_snapshot(const char* session, Values& values);
}
