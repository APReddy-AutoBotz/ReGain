#include "diag_snapshot.h"
#include "../supervision/guard.h"
#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <new>
#include <string_view>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

namespace regain::qnx {
bool snapshot_name(const char* session, char (&name)[96]) {
    const std::string_view id(session);
    if (id.empty() || id.size() > 64 ||
        id.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-") != id.npos) return false;
    return std::snprintf(name, sizeof(name), "/regain-status-%s", session) > 0;
}

bool SnapshotWriter::open(const char* session) {
    if (!snapshot_name(session, name)) return false;
    const int fd = shm_open(name, O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd < 0) return false;
    void* mem = MAP_FAILED;
    if (ftruncate(fd, sizeof(Snapshot)) == 0)
        mem = mmap(nullptr, sizeof(Snapshot), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    close(fd);
    if (mem == MAP_FAILED) { shm_unlink(name); return false; }
    page = new(mem) Snapshot{};
    return true;
}

SnapshotWriter::~SnapshotWriter() {
    if (page) { shm_unlink(name); munmap(page, sizeof(Snapshot)); }
}

void SnapshotWriter::publish(uint64_t gen, uint32_t seq, uint32_t status, uint32_t reason,
                             int assigned, int effective, uint64_t now) {
    if (!page) return;
    values[Generation] = gen; values[Sequence] = seq;
    values[State] = status; values[Reason] = reason;
    ++values[status == RG_APPROVED ? Approved : status == RG_DEGRADED_APPROVED ? Fallback : Stopped];
    values[Assigned] = assigned; values[Effective] = effective; values[GuestTime] = now;
    page->revision.fetch_add(1);
    for (size_t i = 0; i < values.size(); ++i) page->words[i].store(values[i]);
    page->revision.fetch_add(1);
}

int read_snapshot(const char* session, Values& values) {
    char name[96];
    if (!snapshot_name(session, name)) return EINVAL;
    const int fd = shm_open(name, O_RDONLY, 0);
    if (fd < 0) return errno;
    struct stat info{};
    if (fstat(fd, &info) || info.st_size != sizeof(Snapshot)) { close(fd); return EAGAIN; }
    void* mem = mmap(nullptr, sizeof(Snapshot), PROT_READ, MAP_SHARED, fd, 0);
    const int err = errno;
    close(fd);
    if (mem == MAP_FAILED) return err;
    const Snapshot* page = static_cast<const Snapshot*>(mem);
    int result = EAGAIN;
    for (int attempt = 0; attempt < 4; ++attempt) {
        const auto rev = page->revision.load();
        if (!rev || (rev & 1)) continue;
        for (size_t i = 0; i < values.size(); ++i) values[i] = page->words[i].load();
        if (rev == page->revision.load()) { result = 0; break; }
    }
    munmap(mem, sizeof(Snapshot));
    return result;
}
}
