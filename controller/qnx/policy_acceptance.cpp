// QNX acceptance driver. All estimates and candidate computations come from the production code.
#include "../core/policy.h"
#include "observation_reader.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>

namespace {
constexpr double weight = 100.0;
constexpr double period = 0.01;
int failures = 0;

void check(const char* test, bool ok) {
    std::printf("check=%s status=%s\n", test, ok ? "PASS" : "FAIL");
    if (!ok) ++failures;
}

WalkerSensors sample(double left, double right) {
    WalkerSensors s{};
    s.left_normal_n = left;
    s.right_normal_n = s.right_resultant_n = right;
    s.left_contact = left > 0;
    s.right_contact = right > 0;
    return s;
}

const char* name(int phase) {
    const char* names[] = {"unknown", "right", "double", "left"};
    return phase >= Unknown && phase <= LeftSupport ? names[phase] : "invalid";
}

void phase_case(const char* label, PhaseState& state, WalkerSensors s, int expect) {
    const int actual = regain_update_phase(&state, &s, weight);
    std::printf("phase=%s left_n=%.9g right_n=%.9g contact=%d,%d expected=%s actual=%s\n",
                label, s.left_normal_n, s.right_normal_n, s.left_contact, s.right_contact, name(expect), name(actual));
    check(label, actual == expect);
}

void phases() {
    for (int side : {RightSupport, LeftSupport}) {
        PhaseState state{};
        auto onset = side == RightSupport ? sample(0, 80) : sample(80, 0);
        phase_case("cold", state, onset, Unknown);
        phase_case("support", state, onset, side);
        phase_case("bilateral_first", state, sample(25, 85), side);
        phase_case("bilateral_second", state, sample(25, 85), DoubleSupport);
        phase_case("no_contact_first", state, sample(0, 0), DoubleSupport);
        phase_case("no_contact_second", state, sample(0, 0), Unknown);
        phase_case("reattach_first", state, onset, Unknown);
        phase_case("reattach_second", state, onset, side);
        WalkerSensors invalid = onset;
        invalid.left_angle_rad = std::numeric_limits<double>::quiet_NaN();
        phase_case("invalid_resets", state, invalid, Unknown);
        phase_case("after_reset_first", state, onset, Unknown);
        phase_case("after_reset_second", state, onset, side);
    }
    PhaseState state{};
    const double noise[] = {4.9, 4.9, 5.0, 3.0, 2.4, 6.0, 2.5, 2.49, 2.49};
    const int expected[] = {Unknown, Unknown, Unknown, LeftSupport, LeftSupport, LeftSupport,
                            LeftSupport, LeftSupport, Unknown};
    for (size_t i = 0; i < sizeof(noise)/sizeof(noise[0]); ++i)
        phase_case("hysteresis", state, sample(noise[i], 0), expected[i]);
}

struct Train { double last{}, at_16{}; double rows[36]{}; };

Train series(const char* label, WalkerSensors s, double envelope=0.8, int arm=Bilateral) {
    PolicyState state{};
    Train result{};
    bool bounds = true;
    double previous = 0.0;
    for (int i = 0; i < 36; ++i) {
        WalkerCandidate c{};
        if (!regain_propose(&state, &s, arm, weight, envelope, period, &c)) {
            check(label, false);
            return result;
        }
        bounds &= std::abs(c.command) <= 0.5 && std::abs(c.command-previous) <= 0.02 + 1e-12;
        previous = result.last = result.rows[i] = c.command;
        if (i == 15) result.at_16 = c.command;
    }
    std::printf("series=%s arm=%d left_n=%.5f right_n=%.5f resultant_n=%.5f envelope=%.5f cmd16=%.17g cmd36=%.17g\n",
                label, arm, s.left_normal_n, s.right_normal_n, s.right_resultant_n, envelope, result.at_16, result.last);
    check(label, bounds);
    return result;
}

void policies() {
    const auto base = sample(25, 85), low = sample(25, 75), near = sample(25, 79);
    const auto restricted = series("restricted", base);
    const auto healthy = series("healthy", base, 1.0);
    const auto within = series("under_cap", low);
    check("restricted_vs_healthy", restricted.last < healthy.last && healthy.last == 0.0);
    check("under_cap_zero", within.last == 0.0);
    check("exposure_changes_assistance", restricted.last < restricted.at_16);
    auto shear = near;
    shear.right_resultant_n = std::hypot(79.0, 60.0);
    const auto baseline = series("normal_only", near);
    const auto shear_result = series("with_shear", shear);
    check("resultant_changes_assistance", shear_result.last < baseline.last);

    const char missing[] = R"json({"type":"OBSERVATION","version":1,"session_id":"fixture","seq":1,"sim_time_s":0,"host_sent_monotonic_ns":"1","valid":true,"left":{"normal_force_n":25,"resultant_force_n":25,"ground_force_vector_n":[0,0,25],"contact":true,"position_rad":0,"velocity_rad_s":0},"right":{"normal_force_n":79,"resultant_force_n":null,"ground_force_vector_n":null,"contact":true,"position_rad":0,"velocity_rad_s":0},"torso_pitch_rad":0,"pitch_rate_rad_s":0,"com_xz_m":[0,1],"com_velocity_xz_m_s":[0,0]})json";
    regain::qnx::GuestObservation out{};
    const bool parsed = regain::qnx::read_observation_body(missing, sizeof(missing)-1, "fixture", 1, out);
    check("native_optional_fields", parsed && !out.right_resultant_available && !out.right_vector_available &&
          out.sensors.right_resultant_n == 79);
    if (parsed) {
        const auto absent = series("absent_optional_fields", out.sensors);
        check("normal_fallback_series", std::equal(absent.rows, absent.rows+36, baseline.rows));
    }
    auto moving = base;
    moving.pitch_rate_rad_s = 1.0;
    moving.com_vx_m_s = 0.5;
    const auto attenuated = series("body_motion", moving);
    check("attenuation", std::abs(attenuated.last) < std::abs(restricted.last));
    const auto masked_low = series("masked_low", low, 0.8, BilateralAblation);
    const auto masked_high = series("masked_high", base, 0.8, BilateralAblation);
    check("mask_isolates_continuous_load", std::equal(masked_low.rows, masked_low.rows+36, masked_high.rows));
    const auto reset = series("fresh_repeat", base);
    check("repeat_same_commands", std::equal(reset.rows, reset.rows+36, restricted.rows));
    for (int arm = Local; arm <= Passive; ++arm) {
        PolicyState state{};
        double prev=0, peak=0, slew=0;
        bool valid=true;
        for (int i=0; i<100; ++i) {
            auto s = base;
            s.left_velocity_rad_s = i < 40 ? 10.0 : -10.0;
            WalkerCandidate c{};
            valid &= regain_propose(&state, &s, arm, weight, 0.8, period, &c) != 0;
            peak = std::max(peak, std::abs(c.command));
            slew = std::max(slew, std::abs(c.command-prev));
            prev=c.command;
        }
        std::printf("velocity_reversal_arm=%d samples=100 max_abs=%.17g max_slew=%.17g\n", arm, peak, slew);
        check("velocity_reversal_bounds", valid && peak <= 0.5 && slew <= 0.02 + 1e-12);
    }
    PolicyState state{};
    WalkerCandidate candidate{};
    auto invalid = base;
    invalid.left_velocity_rad_s = std::numeric_limits<double>::infinity();
    check("policy_refuses_invalid", !regain_propose(&state, &invalid, Bilateral, weight, 0.8, period, &candidate));
    check("policy_refuses_zero_envelope", !regain_propose(&state, &base, Bilateral, weight, 0, period, &candidate));
    check("policy_refuses_invalid_arm", !regain_propose(&state, &base, -1, weight, 0.8, period, &candidate));
}
}

int main() {
    std::puts("mode=NATIVE_POLICY_ACCEPTANCE input=EXPLICIT_SYNTHETIC_FIXTURES force_unit=N");
    phases();
    policies();
    std::printf("failed_checks=%d\n", failures);
    return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
