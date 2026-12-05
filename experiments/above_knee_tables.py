"""Write the four direction/fault tables from the measured host endpoints."""
import argparse
import csv
from itertools import groupby
from pathlib import Path

from experiments.above_knee_feasibility import DIRECTIONS, DRIVERS, FULL_ARMS


def cell(group, metric):
    if metric in ("completed", "flexion_limit", "extension_limit"):
        return f"{sum(r[metric] == 'True' for r in group)}/{len(group)}"
    values = [float(r[metric]) for r in group]
    lo, hi = min(values), max(values)
    a, b = f"{lo:.5g}", f"{hi:.5g}"
    return a if a == b else f"{a} to {b}"


def table(lines, title, groups, fields):
    lines.extend(["", "## " + title, "", "| Arm | " + " | ".join(title for _, title in fields) + " |",
                  "| " + " | ".join(["---"] * (1 + len(fields))) + " |"])
    for arm, rows in groups:
        lines.append("| " + " | ".join([arm, *(cell(rows, key) for key, _ in fields)]) + " |")


def write(folder):
    with (folder/"analysis/per-run.csv").open(newline="") as f:
        primary = [r for r in csv.DictReader(f) if r["scale"] == "1"]
    with (folder/"g3-reference/per-run.csv").open(newline="") as f:
        primary.extend(csv.DictReader(f))
    for direction in DIRECTIONS:
        for fault in (41, 83):
            rows = [r for r in primary if r["direction"] == direction and int(r["fault_cycle"]) == fault]
            order = [*FULL_ARMS, "K0-G3-replay"]
            groups = [(arm, list(g)) for arm, g in groupby(sorted(rows, key=lambda r: order.index(r["arm"])),
                                                            lambda r: r["arm"])]
            lines = [f"# {direction.capitalize()} transfer, cycle {fault}", "",
                     "Host-only. Each range spans the five velocity offsets and two right-foot envelopes. "
                     "Counts are runs out of ten. The two envelopes reuse the same Arm A mechanics. "
                     "K3 labels give capacity multiplier and engagement delay in milliseconds. "
                     "The K0-G3-replay row uses recorded commands on the host where G3 coverage exists.", "",
                     "Full-precision values for each offset and envelope are in the "
                     "[live matrix](analysis/per-run.csv) and [G3 reference readback](g3-reference/per-run.csv)."]
            table(lines, "Knee and completion", groups, [
                ("completed", "Completed"), ("additional_flexion_deg", "Additional flexion vs K1 (°)"),
                ("peak_flexion_deg_s", "Peak flexion speed (°/s)"), ("flexion_limit", "Flexion limit"),
                ("extension_limit", "Extension limit"), ("peak_brake_nm", "Peak brake (N·m)"), ("slip_s", "Slip (s)")])
            for side in ("right", "left"):
                fields = [(side+"_peak_n", "Peak resultant (N)"), (side+"_peak_rate_n_s", "Peak loading rate (N/s)"),
                          (side+"_impulse_ns", "Resultant impulse (N·s)")]
                if side == "right":
                    fields.append(("paired_right_peak_delta_n", "Paired peak change vs K1 (N)"))
                table(lines, side.capitalize() + " foot", groups, fields)
            table(lines, "External support and trunk", groups, [
                ("support_peak_n", "Peak horizontal (N)"), ("support_rms_n", "RMS horizontal (N)"),
                ("support_impulse_ns", "Absolute impulse (N·s)"), ("pitch_peak_rad", "Peak abs pitch (rad)"),
                ("pitch_rate_peak_rad_s", "Peak abs pitch rate (rad/s)")])
            for joint in DRIVERS:
                table(lines, joint.replace("_", " ").capitalize() + " driver", groups, [
                    (joint+"_peak_nm", "Peak abs torque (N·m)"), (joint+"_saturation_s", "Saturated (s)"),
                    (joint+"_work_j", "Signed work (J)"), (joint+"_abs_work_j", "Absolute work (J)")])
            table(lines, "Original G3 right normal-force envelope window", groups, [
                ("envelope_peak_excess_n", "Peak excess (N)"), ("envelope_excess_s", "Time above (s)"),
                ("envelope_excess_ns", "Excess integral (N·s)")])
            with (folder/f"{direction}-{fault}.md").open("x", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("evidence_folder", type=Path)
    write(ap.parse_args().evidence_folder)
