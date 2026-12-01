/* One immutable synthetic observation. This program cannot authorize a command. */
#if defined(__QNXNTO__)
#define REPLAY_PLATFORM "QNX"
#elif defined(REGAIN_HOST_REPLAY_TEST)
#define REPLAY_PLATFORM "HOST-ONLY"
#else
#error Build for QNX or explicitly select the POSIX host-only test mode.
#endif

#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "replay_fixture.h"

_Static_assert(sizeof(golden_body) > 0 && sizeof(golden_body) <= 16384, "invalid frozen fixture size");

static uint32_t crc32(const unsigned char *bytes, size_t length) {
    uint32_t reg = UINT32_MAX;
    for (size_t i = 0; i < length; ++i) {
        reg ^= bytes[i];
        for (unsigned bit = 0; bit < 8; ++bit) {
            reg = (reg >> 1) ^ ((reg & 1) ? UINT32_C(0xedb88320) : 0);
        }
    }
    return reg ^ UINT32_MAX;
}

static int read_fixture(unsigned char *body) {
    unsigned char head[4];
    if (fread(head, 1, sizeof(head), stdin) != sizeof(head)) return -1;
    const uint32_t length = ((uint32_t)head[0] << 24) | ((uint32_t)head[1] << 16) |
                            ((uint32_t)head[2] << 8) | head[3];
    if (length != sizeof(golden_body) || fread(body, 1, length, stdin) != length) return -1;
    return fgetc(stdin) == EOF && !ferror(stdin) ? 0 : -1;
}

static int monotonic_ns(uint64_t *result) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) == -1) return -1;
    *result = (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
    return 0;
}

int main(void) {
    unsigned char received[sizeof(golden_body)];
    uint64_t start, finish;
    alarm(15);
    if (read_fixture(received)) {
        fputs("invalid replay length, truncated input, or extra bytes\n", stderr);
        return 1;
    }
    if (monotonic_ns(&start)) { perror("clock_gettime"); return 1; }
    if (memcmp(received, golden_body, sizeof(received)) != 0) {
        fputs("observation differs from the frozen fixture\n", stderr);
        return 1;
    }
    const uint32_t crc = crc32(received, sizeof(received));
    if (monotonic_ns(&finish)) { perror("clock_gettime"); return 1; }
    char response[512];
    const int length = snprintf(response, sizeof(response),
        "{\"version\":1,\"type\":\"REPLAY_RESULT\",\"mode\":\"HOST-REPLAY\","
        "\"platform\":\"" REPLAY_PLATFORM "\",\"session_id\":\"%s\",\"seq\":%d,"
        "\"host_sent_monotonic_ns\":\"%s\",\"body_bytes\":%zu,\"crc32\":\"%08" PRIx32
        "\",\"peer_compute_ns\":\"%" PRIu64 "\"}", fixture_session, fixture_seq, fixture_token,
        sizeof(received), crc, finish - start);
    if (length <= 0 || (size_t)length >= sizeof(response)) return 1;
    const unsigned char prefix[4] = {0, 0, (unsigned char)(length >> 8), (unsigned char)length};
    return fwrite(prefix, 1, 4, stdout) != 4 ||
           fwrite(response, 1, (size_t)length, stdout) != (size_t)length || fflush(stdout) == EOF;
}
