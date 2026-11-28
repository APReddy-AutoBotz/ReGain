// Native T07 fixture. Feed fixed contract examples, including EOF, to the actual
// production child; collect its exact stdout frames, exit and scheduler diagnostics.
#include <arpa/inet.h>
#include <sys/wait.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <signal.h>

namespace {
const std::string base = R"json({"type":"OBSERVATION","version":1,"session_id":"wire-fixture","seq":1,"sim_time_s":1,"host_sent_monotonic_ns":"31","valid":true,"left":{"normal_force_n":25,"resultant_force_n":25,"ground_force_vector_n":[0,0,25],"contact":true,"position_rad":0,"velocity_rad_s":0},"right":{"normal_force_n":85,"resultant_force_n":85,"ground_force_vector_n":[0,0,85],"contact":true,"position_rad":0,"velocity_rad_s":0},"torso_pitch_rad":0,"pitch_rate_rad_s":0,"com_xz_m":[0,1],"com_velocity_xz_m_s":[0,0]})json";
std::string prefix(uint32_t n) {
    const uint32_t be = htonl(n);
    return std::string(reinterpret_cast<const char*>(&be), sizeof(be));
}
std::string frame(const std::string& s) { return prefix(s.size()) + s; }
std::string change(const char* old, const char* replacement) {
    std::string result = base;
    result.replace(result.find(old), std::strlen(old), replacement);
    return frame(result);
}

struct Trial {
    const char* label;
    std::string bytes;
    const char* arm;
    int exit_code;
    int frames;
    const char* expected_second;
};

bool trusted_name(const std::string& path, const char* stem) {
    const std::string start = std::string("/tmp/regain-20261128/") + stem + "-";
    return path.size() == start.size() + 16 && path.compare(0, start.size(), start) == 0 &&
           path.find_first_not_of("0123456789abcdef", start.size()) == std::string::npos;
}

bool run(const char* program, const Trial& t) {
    FILE *in = std::tmpfile(), *out = std::tmpfile();
    if (!in || !out) { std::perror("tmpfile"); return false; }
    if (std::fwrite(t.bytes.data(), 1, t.bytes.size(), in) != t.bytes.size() ||
        std::fflush(in) || std::fseek(in, 0, SEEK_SET)) return false;
    const pid_t pid = fork();
    if (pid < 0) { std::perror("fork"); return false; }
    if (pid == 0) {
        if (setpgid(0,0) || dup2(fileno(in), STDIN_FILENO) < 0 || dup2(fileno(out), STDOUT_FILENO) < 0)
            _exit(125);
        execl(program, program, "wire-fixture", t.arm, "100", "0.8", static_cast<char*>(nullptr));
        _exit(126);
    }
    int status = 0;
    bool done = false;
    for (int i=0; i<500; ++i) {
        const pid_t got = waitpid(pid, &status, WNOHANG);
        if (got == pid) { done=true; break; }
        if (got < 0 && errno != EINTR) break;
        usleep(10000);
    }
    if (!done) {
        // This group belongs only to the child launched above and its native workers.
        if (getpgid(pid) == pid) kill(-pid, SIGKILL);
        else kill(pid, SIGKILL);
        while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {}
    }
    std::fclose(in);
    std::rewind(out);
    int frames = 0;
    bool complete = true;
    std::string ready, reply;
    for (;;) {
        uint32_t net = 0;
        const size_t n = std::fread(&net,1,4,out);
        if (n == 0 && std::feof(out)) break;
        const uint32_t size=ntohl(net);
        if (n != 4 || !size || size > 2048 || frames >= 4) { complete=false; break; }
        std::string body(size,'\0');
        if (std::fread(body.data(),1,size,out) != size) { complete=false; break; }
        if (frames++ == 0) ready=body;
        else reply=body;
        std::printf("frame %s %s\n", t.label, body.c_str());
    }
    std::fclose(out);
    const int exit_code = done && WIFEXITED(status) ? WEXITSTATUS(status) : -1;
    const bool valid = complete && frames == t.frames && exit_code == t.exit_code &&
                       ready.find("\"type\":\"READY\"") != std::string::npos &&
                       (t.frames == 1 || reply.find(t.expected_second) != std::string::npos);
    std::printf("case=%s bytes_sent=%zu bounded_exit=%d child_exit=%d frames=%d expected_exit=%d expected_frames=%d status=%s\n",
                t.label, t.bytes.size(), done, exit_code, frames, t.exit_code, t.frames, valid?"PASS":"FAIL");
    return valid;
}
}

int main(int argc, char** argv) {
    // Complete each transcript write before the next child inherits this capture.
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    if (argc != 3 || !trusted_name(argv[1], "regain-loop-scheduled") ||
            !trusted_name(argv[2], "regain-loop-bad-candidate")) return 2;
    const std::string legal = frame(base);
    const std::vector<Trial> invalid = {
        {"version",change("\"version\":1","\"version\":2"),"A",1,1,""},
        {"session",change("wire-fixture","foreign"),"A",1,1,""},
        {"skipped",change("\"seq\":1","\"seq\":2"),"A",1,1,""},
        {"invalid_flag",change("\"valid\":true","\"valid\":false"),"A",1,1,""},
        {"malformed_json",frame("{"),"A",1,1,""},
        {"nan",change("\"torso_pitch_rad\":0","\"torso_pitch_rad\":NaN"),"A",1,1,""},
        {"negative_normal",change("\"normal_force_n\":25","\"normal_force_n\":-1"),"A",1,1,""},
        {"empty",prefix(0),"A",1,1,""},
        {"oversize",prefix(16385),"A",1,1,""},
        {"duplicate",legal+legal,"A",1,2,"\"status\":\"APPROVED\""},
        {"short_header",prefix(30).substr(0,2),"A",1,1,""},
        {"short_body",prefix(500)+"{","A",1,1,""},
        {"fresh_valid",legal,"A",0,2,"\"status\":\"APPROVED\""},
    };
    const std::vector<Trial> bounds = {
        {"positive_bound",legal,"A",1,2,"\"reason\":\"BOUNDS\""},
        {"negative_bound",legal,"B",1,2,"\"reason\":\"BOUNDS\""},
        {"nonfinite_candidate",legal,"C",1,2,"\"reason\":\"BOUNDS\""},
        {"excess_slew",legal,"C-ablation",1,2,"\"reason\":\"SLEW\""},
    };
    bool ok = true;
    for (const auto& t : invalid) ok = run(argv[1],t) && ok;
    for (const auto& t : bounds) ok = run(argv[2],t) && ok;
    std::printf("wire_native_matrix=%s\n", ok?"PASS":"FAIL");
    return ok?0:1;
}
