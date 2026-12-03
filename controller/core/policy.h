#pragma once

#ifdef _WIN32
#define REGAIN_POLICY_EXPORT __declspec(dllexport)
#else
#define REGAIN_POLICY_EXPORT
#endif

// In-process C ABI. Never transmit these records across the host/guest wire.
enum PolicyArm { Local, Mirror, Bilateral, BilateralAblation, FixedPhase, Passive };
enum AnkleSide { LeftAnkle, RightAnkle };
enum Phase { Unknown, RightSupport, DoubleSupport, LeftSupport };
enum CandidateReason { LocalImpedance, MirroredMotion, BilateralLoad, Posture,
                       FixedPhaseBias, ZeroInput, UncertainContact };

struct WalkerSensors {
    double left_normal_n, right_normal_n, right_resultant_n;
    double left_angle_rad, right_angle_rad, left_velocity_rad_s, right_velocity_rad_s;
    double pitch_rad, pitch_rate_rad_s, com_vx_m_s;
    int left_contact, right_contact;
};

struct PhaseState {
    int phase, pending, consecutive;
    int own_loaded, opposite_loaded;
};

// Zero-initialize separately for each new run. One state per policy worker.
struct PolicyState {
    PhaseState contact;
    double last_command, excess_integral_bw_s, violation_dwell_s;
};

struct WalkerCandidate {
    double command;
    int phase, reason;
};

extern "C" {
REGAIN_POLICY_EXPORT int regain_update_phase(PhaseState* state, const WalkerSensors* observation,
                                              double weight_n);
REGAIN_POLICY_EXPORT int regain_propose_side(PolicyState* state, const WalkerSensors* observation, int side,
                                             double left_resultant_n, int arm, double weight_n,
                                             double envelope_fraction, double period_s, WalkerCandidate* candidate);
REGAIN_POLICY_EXPORT int regain_propose(PolicyState* state, const WalkerSensors* observation, int arm,
                                        double weight_n, double envelope_fraction, double period_s,
                                        WalkerCandidate* candidate);
}
