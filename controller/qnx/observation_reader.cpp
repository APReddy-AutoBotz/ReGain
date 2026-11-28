#include "observation_reader.h"

// C-runtime numeric conversion, in the default C numeric locale of the
// standalone ingress process. The test build uses the Linux host's libc.
extern "C" double strtod(const char*, char**);

namespace regain::qnx {
namespace {
constexpr size_t max_body = 16384;
constexpr double max_double = 0x1.fffffffffffffp1023;

bool digit(char c) { return c >= '0' && c <= '9'; }
bool token_char(char c) {
    return digit(c) || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '-' || c == '_';
}
bool equal(const char* a, const char* b) {
    while (*a && *a == *b) { ++a; ++b; }
    return *a == *b;
}
bool uint_decimal(const char* text, uint64_t limit, uint64_t& value) {
    if (!*text || (*text == '0' && text[1])) return false;
    value = 0;
    for (; *text; ++text) {
        if (!digit(*text)) return false;
        const unsigned part = static_cast<unsigned>(*text - '0');
        if (value > (limit - part) / 10) return false;
        value = value * 10 + part;
    }
    return true;
}

// Schema-directed, fixed-depth reader. No object tree, arbitrary recursion,
// dynamically sized strings or allocations. All accepted v1 strings use only
// ASCII identifier characters, including when represented as JSON \u escapes.
class Reader {
public:
    Reader(const char* data, size_t length) : p(data), end(data + length) {}

    bool done() { space(); return p == end; }
    bool take(char c) {
        space();
        if (p == end || *p != c) return false;
        ++p;
        return true;
    }
    bool literal(const char* text) {
        space();
        const char* next = p;
        while (*text) {
            if (next == end || *next++ != *text++) return false;
        }
        p = next;
        return true;
    }
    template<size_t N>
    bool identifier(char (&dest)[N]) {
        if (!take('"')) return false;
        size_t count = 0;
        while (p != end && *p != '"') {
            char c = *p++;
            if (c == '\\') {
                if (end - p < 5 || *p++ != 'u') return false;
                unsigned code = 0;
                for (int i = 0; i < 4; ++i) {
                    const char h = *p++;
                    if (digit(h)) code = code * 16 + unsigned(h - '0');
                    else if (h >= 'a' && h <= 'f') code = code * 16 + unsigned(h - 'a' + 10);
                    else if (h >= 'A' && h <= 'F') code = code * 16 + unsigned(h - 'A' + 10);
                    else return false;
                }
                if (code > 127) return false;
                c = static_cast<char>(code);
            }
            if (!token_char(c) || count >= N - 1) return false;
            dest[count++] = c;
        }
        if (p == end || count == 0) return false;
        ++p;
        dest[count] = '\0';
        return true;
    }
    bool positive_integer(uint32_t& value) {
        space();
        if (p == end || *p < '1' || *p > '9') return false;
        value = 0;
        do {
            const unsigned part = static_cast<unsigned>(*p++ - '0');
            if (value > (2147483647u - part) / 10u) return false;
            value = 10 * value + part;
        } while (p != end && digit(*p));
        return delimiter();
    }
    bool number(double& result) {
        space();
        const char* start = p;
        if (p != end && *p == '-') ++p;
        if (p == end || !digit(*p)) return false;
        if (*p == '0') ++p;
        else while (p != end && digit(*p)) ++p;
        if (p != end && *p == '.') {
            ++p;
            if (!digits()) return false;
        }
        if (p != end && (*p == 'E' || *p == 'e')) {
            ++p;
            if (p != end && (*p == '+' || *p == '-')) ++p;
            if (!digits()) return false;
        }
        // A known delimiter terminates the conversion inside the supplied
        // buffer, even when its caller has provided no trailing NUL.
        if (!delimiter()) return false;
        char* stop = nullptr;
        result = strtod(start, &stop);
        return stop == p && result >= -max_double && result <= max_double;
    }
    template<size_t N>
    bool vector(double (&values)[N]) {
        if (!take('[')) return false;
        for (size_t i = 0; i < N; ++i) {
            if ((i && !take(',')) || !number(values[i])) return false;
        }
        return take(']');
    }
    template<size_t N, typename ValueReader>
    bool object(const char* const (&names)[N], ValueReader read_value) {
        static_assert(N < 32);
        if (!take('{')) return false;
        uint32_t seen = 0;
        do {
            char key[65];
            if (!identifier(key) || !take(':')) return false;
            size_t field = 0;
            while (field < N && !equal(key, names[field])) ++field;
            if (field == N || (seen & (1u << field))) return false;
            seen |= 1u << field;
            if (!read_value(field)) return false;
        } while (take(','));
        return take('}') && seen == (1u << N) - 1;
    }

private:
    const char* p;
    const char* end;
    static bool whitespace(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }
    void space() { while (p != end && whitespace(*p)) ++p; }
    bool delimiter() const {
        return p != end && (whitespace(*p) || *p == ',' || *p == '}' || *p == ']');
    }
    bool digits() {
        const char* start = p;
        while (p != end && digit(*p)) ++p;
        return p != start;
    }
};

struct Foot {
    double normal, resultant, xyz[3], angle, velocity;
    bool contact, has_resultant, has_vector;
};

bool read_foot(Reader& r, Foot& f) {
    static constexpr const char* keys[] = {"normal_force_n", "resultant_force_n", "ground_force_vector_n",
                                           "contact", "position_rad", "velocity_rad_s"};
    return r.object(keys, [&](size_t i) {
        switch (i) {
            case 0: return r.number(f.normal) && f.normal >= 0;
            case 1:
                f.has_resultant = !r.literal("null");
                return !f.has_resultant || (r.number(f.resultant) && f.resultant >= 0);
            case 2:
                f.has_vector = !r.literal("null");
                return !f.has_vector || r.vector(f.xyz);
            case 3:
                f.contact = r.literal("true");
                return f.contact || r.literal("false");
            case 4: return r.number(f.angle);
            default: return r.number(f.velocity);
        }
    });
}
}

bool read_observation_body(const char* body, size_t bytes, const char* expected_session,
                           uint32_t expected_seq, GuestObservation& out) {
    if (!body || bytes == 0 || bytes > max_body || !expected_session ||
        expected_seq == 0 || expected_seq > 2147483647u) return false;
    // The length-delimited source may be backed by a non-terminated frame.
    // Give libc's strtod a real C string while retaining the original end
    // for every grammar check, including rejection of embedded NUL bytes.
    char terminated[max_body + 1];
    for (size_t i = 0; i < bytes; ++i) terminated[i] = body[i];
    terminated[bytes] = '\0';
    Reader r(terminated, bytes);
    GuestObservation parsed{};
    Foot left{}, right{};
    double com[2], velocity[2];
    static constexpr const char* keys[] = {"type", "version", "session_id", "seq", "sim_time_s",
        "host_sent_monotonic_ns", "valid", "left", "right", "torso_pitch_rad", "pitch_rate_rad_s",
        "com_xz_m", "com_velocity_xz_m_s"};
    const bool valid = r.object(keys, [&](size_t field) {
        switch (field) {
            case 0: {
                char kind[16];
                return r.identifier(kind) && equal(kind, "OBSERVATION");
            }
            case 1: {
                uint32_t version;
                return r.positive_integer(version) && version == 1;
            }
            case 2: return r.identifier(parsed.session) && equal(parsed.session, expected_session);
            case 3: return r.positive_integer(parsed.seq) && parsed.seq == expected_seq;
            case 4: return r.number(parsed.sim_time_s) && parsed.sim_time_s >= 0;
            case 5: {
                uint64_t token;
                return r.identifier(parsed.host_token) && uint_decimal(parsed.host_token, UINT64_MAX, token);
            }
            case 6: return r.literal("true");
            case 7: return read_foot(r, left);
            case 8: return read_foot(r, right);
            case 9: return r.number(parsed.sensors.pitch_rad);
            case 10: return r.number(parsed.sensors.pitch_rate_rad_s);
            case 11: return r.vector(com);
            default: return r.vector(velocity);
        }
    });
    if (!valid || !r.done()) return false;
    parsed.sensors.left_normal_n = left.normal;
    parsed.sensors.right_normal_n = right.normal;
    parsed.sensors.left_angle_rad = left.angle;
    parsed.sensors.right_angle_rad = right.angle;
    parsed.sensors.left_velocity_rad_s = left.velocity;
    parsed.sensors.right_velocity_rad_s = right.velocity;
    parsed.sensors.left_contact = left.contact;
    parsed.sensors.right_contact = right.contact;
    parsed.left_resultant_available = left.has_resultant;
    parsed.right_resultant_available = right.has_resultant;
    parsed.left_resultant_n = left.has_resultant ? left.resultant : left.normal;
    parsed.sensors.right_resultant_n = right.has_resultant ? right.resultant : right.normal;
    parsed.left_vector_available = left.has_vector;
    parsed.right_vector_available = right.has_vector;
    for (size_t i = 0; i < 3; ++i) {
        parsed.left_force_xyz_n[i] = left.xyz[i];
        parsed.right_force_xyz_n[i] = right.xyz[i];
    }
    parsed.com_x_m = com[0]; parsed.com_z_m = com[1];
    parsed.sensors.com_vx_m_s = velocity[0]; parsed.com_vz_m_s = velocity[1];
    out = parsed;
    return true;
}
}
