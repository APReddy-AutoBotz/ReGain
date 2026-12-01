// The restricted QEMU user network forwards host loopback to the private guest NIC.
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <unistd.h>
#include <array>
#include <cerrno>
#include <cstdio>

namespace {
bool read_all(int fd, void* buffer, size_t remaining) {
    auto* dst = static_cast<char*>(buffer);
    while (remaining) {
        const auto got = read(fd, dst, remaining);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) return false;
        dst += got;
        remaining -= static_cast<size_t>(got);
    }
    return true;
}
}

// Only ingress owns this connection. Failure exits the child and disconnects
// its supervisor peer before the first observation can be registered.
bool open_tcp_ingress() {
    std::array<unsigned char, 32> expected{}, supplied{};
    if (!read_all(STDIN_FILENO, expected.data(), expected.size())) {
        std::fputs("missing SSH launch token\n", stderr);
        return false;
    }
    const int server = socket(AF_INET, SOCK_STREAM, 0);
    const int on = 1;
    sockaddr_in address{};
    address.sin_family = AF_INET;
    address.sin_port = htons(45223);
    inet_pton(AF_INET, "10.0.2.15", &address.sin_addr);
    if (server < 0 || setsockopt(server, SOL_SOCKET, SO_REUSEADDR, &on, sizeof(on)) ||
        bind(server, reinterpret_cast<sockaddr*>(&address), sizeof(address)) || listen(server, 1)) {
        std::perror("TCP listen");
        return false;
    }
    if (write(STDOUT_FILENO, "LISTEN\n", 7) != 7) return false;
    pollfd wait{server, POLLIN, 0};
    if (poll(&wait, 1, 5000) != 1 || !(wait.revents & POLLIN)) {
        std::fputs("TCP accept timeout or error\n", stderr);
        return false;
    }
    const int peer = accept(server, nullptr, nullptr);
    close(server);
    const timeval timeout{5, 0};
    if (peer < 0 || setsockopt(peer, IPPROTO_TCP, TCP_NODELAY, &on, sizeof(on)) ||
        setsockopt(peer, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout))) {
        std::perror("TCP session setup");
        return false;
    }
    uint32_t size = 0;
    if (!read_all(peer, &size, sizeof(size)) || ntohl(size) != expected.size() ||
        !read_all(peer, supplied.data(), supplied.size()) || expected != supplied) {
        std::fputs("TCP authentication failed\n", stderr);
        return false;
    }
    if (dup2(peer, STDIN_FILENO) < 0 || dup2(peer, STDOUT_FILENO) < 0) return false;
    close(peer);
    return true;
}
