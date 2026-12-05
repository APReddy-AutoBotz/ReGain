#pragma once

#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <devctl.h>
#include <fcntl.h>
#include <sys/procfs.h>
#include <sys/procmgr.h>
#include <unistd.h>

namespace regain::qnx {

// EOL skips inherited locks. Check the effective table, including the default
// for future abilities, before allowing this child to announce readiness.
inline bool denied_and_locked(unsigned flags) {
    constexpr unsigned grants = PROCFS_ABLE_ALLOW_ROOT | PROCFS_ABLE_ALLOW_NONROOT |
                                PROCFS_ABLE_DEFAULT_ROOT | PROCFS_ABLE_DEFAULT_NONROOT;
    return (flags & (grants | PROCFS_ABLE_LOCK)) == PROCFS_ABLE_LOCK;
}

inline int check_policy_abilities(int fd) {
    procfs_abilities header{};
    int error = devctl(fd, DCMD_PROC_ABILITIES, &header, sizeof(header), nullptr);
    if (error != ENOSPC) return error ? error : EPROTO;
    const size_t size = header.nbytes;
    auto* table = static_cast<procfs_abilities*>(std::malloc(size));
    if (!table) return ENOMEM;
    error = devctl(fd, DCMD_PROC_ABILITIES, table, size, nullptr);
    if (!error) {
        const size_t count = size_t(table->snables) + table->dnables;
        if (!denied_and_locked(table->eol_flags)) error = EPERM;
        for (size_t id = 0; id < count && !error; ++id) {
            if (!denied_and_locked(table->ables[id])) error = EPERM;
        }
    }
    std::free(table);
    return error;
}

inline void restrict_policy_abilities() {
    const int error = procmgr_ability(0, PROCMGR_ADN_ROOT | PROCMGR_ADN_NONROOT |
        PROCMGR_AOP_DENY | PROCMGR_AOP_LOCK | PROCMGR_AID_EOL);
    int status = error;
    if (!status) {
        const int fd = open("/proc/self/ctl", O_RDONLY | O_CLOEXEC);
        status = fd == -1 ? errno : check_policy_abilities(fd);
        if (fd != -1) close(fd);
    }
    if (status) {
        std::fprintf(stderr, "policy ability lockdown failed: %s (%d)\n", std::strerror(status), status);
        _exit(EXIT_FAILURE);
    }
}

} // namespace regain::qnx
