#include "policy.h"

namespace {
constexpr double max_double = 0x1.fffffffffffffp+1023;
constexpr double max_command = 0.5;
constexpr double slew_per_s = 2.0;

bool finite(double value) { return value >= -max_double && value <= max_double; }
double magnitude(double v) { return v < 0.0 ? -v : v; }
double clamp(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }

struct RelativeSensors {
    double own_normal_n, opposite_normal_n, opposite_resultant_n;
    double own_angle_rad, opposite_angle_rad, own_velocity_rad_s, opposite_velocity_rad_s;
    double pitch_rad, pitch_rate_rad_s, com_vx_m_s;
    int own_contact, opposite_contact;
};

RelativeSensors orient(const WalkerSensors& s, int side, double left_resultant_n) {
    if (side == LeftAnkle) {
        return {s.left_normal_n, s.right_normal_n, s.right_resultant_n,
                s.left_angle_rad, s.right_angle_rad, s.left_velocity_rad_s, s.right_velocity_rad_s,
                s.pitch_rad, s.pitch_rate_rad_s, s.com_vx_m_s, s.left_contact, s.right_contact};
    }
    return {s.right_normal_n, s.left_normal_n, left_resultant_n,
            s.right_angle_rad, s.left_angle_rad, s.right_velocity_rad_s, s.left_velocity_rad_s,
            s.pitch_rad, s.pitch_rate_rad_s, s.com_vx_m_s, s.right_contact, s.left_contact};
}

bool valid_observation(const RelativeSensors& s) {
    return finite(s.own_normal_n) && s.own_normal_n >= 0 && finite(s.opposite_normal_n) &&
           s.opposite_normal_n >= 0 && finite(s.opposite_resultant_n) && s.opposite_resultant_n >= 0 &&
           finite(s.own_angle_rad) && finite(s.opposite_angle_rad) && finite(s.own_velocity_rad_s) &&
           finite(s.opposite_velocity_rad_s) && finite(s.pitch_rad) && finite(s.pitch_rate_rad_s) &&
           finite(s.com_vx_m_s) && (s.own_contact == 0 || s.own_contact == 1) &&
           (s.opposite_contact == 0 || s.opposite_contact == 1);
}

int loaded(int contact, double normal_n, double weight_n, int previously_loaded) {
    const double threshold = previously_loaded ? 0.025 : 0.05;
    return contact && normal_n >= threshold * weight_n;
}

int update_contacts(PhaseState& state, const RelativeSensors& s, double weight_n, int side) {
    state.own_loaded = loaded(s.own_contact, s.own_normal_n, weight_n, state.own_loaded);
    state.opposite_loaded = loaded(s.opposite_contact, s.opposite_normal_n, weight_n, state.opposite_loaded);
    const int own_support = side == LeftAnkle ? LeftSupport : RightSupport;
    const int opposite_support = side == LeftAnkle ? RightSupport : LeftSupport;
    const int measured = state.own_loaded ? (state.opposite_loaded ? DoubleSupport : own_support)
                                           : (state.opposite_loaded ? opposite_support : Unknown);
    if (measured != state.pending) {
        state.pending = measured;
        state.consecutive = 1;
    } else if (state.consecutive < 2) {
        ++state.consecutive;
    }
    if (state.consecutive >= 2) state.phase = measured;
    return state.phase;
}

double impedance(double target_angle, double target_velocity, const RelativeSensors& s) {
    const double position_error = target_angle - clamp(s.own_angle_rad, -1.0, 1.0);
    const double velocity_error = target_velocity - clamp(s.own_velocity_rad_s, -12.0, 12.0);
    return 1.1 * position_error + 0.06 * velocity_error;
}

double load_adjustment(PolicyState& state, const RelativeSensors& s, int phase, bool ablated,
                       double weight, double envelope, double dt) {
    // C-ablation removes continuous opposite-side force features before the observer updates.
    const double normal_bw = ablated ? 0.0 : clamp(s.opposite_normal_n / weight, 0.0, 3.0);
    const double resultant_bw = ablated ? 0.0 : clamp(s.opposite_resultant_n / weight, 0.0, 3.0);
    const double excess = clamp(normal_bw - envelope, 0.0, 2.0);
    state.excess_integral_bw_s = clamp((1.0 - dt) * state.excess_integral_bw_s + dt * excess, 0.0, 1.0);
    state.violation_dwell_s = excess > 0 ? clamp(state.violation_dwell_s + dt, 0.0, 0.5) : 0.0;
    if (phase != DoubleSupport) return 0.0;

    // A separate resultant term addresses peaks. The configured envelope is for normal force.
    const double peak_indicator = clamp(resultant_bw - 0.90, 0.0, 1.0);
    const double adjustment = clamp(1.4 * excess + 0.6 * peak_indicator +
                                    1.6 * state.excess_integral_bw_s + 0.35 * state.violation_dwell_s,
                                    0.0, 0.38);
    const double own_engagement = clamp((s.own_normal_n / weight) / 0.14, 0.0, 1.0);
    return own_engagement * adjustment;
}

double body_scale(const RelativeSensors& s) {
    // Downweight load intervention during pitch excursion or rapid fore-aft COM motion.
    return 1.0 / (1.0 + 4.0 * clamp(magnitude(s.pitch_rad), 0.0, 1.0)
                      + 0.8 * clamp(magnitude(s.pitch_rate_rad_s), 0.0, 5.0)
                      + 2.0 * clamp(magnitude(s.com_vx_m_s), 0.0, 3.0));
}
}

extern "C" int regain_update_phase(PhaseState* state, const WalkerSensors* observation, double weight_n) {
    if (!state) return Unknown;
    if (!observation || !valid_observation(orient(*observation, LeftAnkle, 0.0)) || !finite(weight_n) || weight_n <= 0) {
        *state = {};
        return Unknown;
    }
    return update_contacts(*state, orient(*observation, LeftAnkle, 0.0), weight_n, LeftAnkle);
}

extern "C" int regain_propose(PolicyState* state, const WalkerSensors* observation, int arm,
                              double weight_n, double envelope_fraction, double period_s,
                              WalkerCandidate* candidate) {
    return regain_propose_side(state, observation, LeftAnkle, 0.0, arm, weight_n, envelope_fraction, period_s, candidate);
}

extern "C" int regain_propose_side(PolicyState* state, const WalkerSensors* observation, int side,
                                   double left_resultant_n, int arm, double weight_n, double envelope_fraction,
                                   double period_s, WalkerCandidate* candidate) {
    if (!state || !observation || !candidate || (side != LeftAnkle && side != RightAnkle)) return 0;
    const auto s = orient(*observation, side, left_resultant_n);
    if (!valid_observation(s) ||
        !finite(weight_n) || weight_n <= 0 || !finite(envelope_fraction) || envelope_fraction <= 0 ||
        envelope_fraction > 2 || !finite(period_s) || period_s <= 0 || period_s > 0.05 ||
        arm < Local || arm > Passive) return 0;

    const int phase = update_contacts(state->contact, s, weight_n, side);
    int reason = LocalImpedance;
    double target = impedance(0.0, 0.0, s);
    switch (arm) {
        case Local: break;
        case Mirror:
            reason = MirroredMotion;
            target = impedance(clamp(s.opposite_angle_rad, -0.35, 0.35),
                               clamp(s.opposite_velocity_rad_s, -2.5, 2.5), s);
            break;
        case Bilateral:
        case BilateralAblation: {
            const double adjustment = load_adjustment(*state, s, phase, arm == BilateralAblation,
                                                      weight_n, envelope_fraction, period_s);
            reason = adjustment > 0.0 ? BilateralLoad : Posture;
            // G1 identifies this direction only on the free-pitch transfer plant.
            target -= body_scale(s) * adjustment;
            if (phase == Unknown) { target = 0.0; reason = UncertainContact; }
            break;
        }
        case FixedPhase:
            reason = FixedPhaseBias;
            target = phase == DoubleSupport ? -0.18 : 0.0;
            break;
        case Passive:
            reason = ZeroInput;
            target = 0.0;
            break;
    }
    const double bounded = clamp(target, -max_command, max_command);
    const double max_change = slew_per_s * period_s;
    state->last_command = clamp(bounded, state->last_command - max_change, state->last_command + max_change);
    *candidate = {state->last_command, phase, reason};
    return 1;
}
