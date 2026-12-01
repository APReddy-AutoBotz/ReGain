"""Deterministic host tests of slot accounting and native telemetry decoding."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments.paced_native import STAGES, quantiles, summarize, telemetry, timeline


class SimulatedClock:
    def __init__(self):
        self.ns = 0
        self.next_oversleep_ns = 0

    def now(self):
        return self.ns

    def sleep(self, seconds):
        self.ns += round(seconds*1e9) + self.next_oversleep_ns
        self.next_oversleep_ns = 0

    def approve(self, row, work=2):
        self.ns += 1
        row.update(status="APPROVED", approval_qpc_ns=self.ns, physics_steps=4)
        self.ns += work-1
        row["callback_end_qpc_ns"] = self.ns


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.clock = SimulatedClock()

    def run_slots(self, count, attempt, lead=0):
        return timeline(count, 10, lead, attempt, clock=self.clock.now, sleep=self.clock.sleep)

    def test_on_time_absolute_schedule(self):
        rows = self.run_slots(3,self.clock.approve,lead=5)
        self.assertEqual([r["release_qpc_ns"] for r in rows],[5,15,25])
        result = summarize(rows)
        self.assertEqual(result["slots_without_on_time_completion"],0)
        self.assertEqual(result["physics_steps"],12)
        self.assertEqual(result["soft_miss_fraction_attempted"],0)

    def test_work_spanning_release_cannot_trigger_catchup(self):
        def attempt(row):
            self.clock.approve(row, work=25 if row["slot"]==1 else 2)
        rows = self.run_slots(4,attempt)
        self.assertEqual([r["status"] for r in rows],["APPROVED","SKIPPED_BUSY","SKIPPED_BUSY","APPROVED"])
        self.assertEqual(rows[-1]["release_qpc_ns"],30)
        result = summarize(rows)
        self.assertEqual((result["first_soft_miss_slot"],result["first_skipped_slot"]),(1,2))
        self.assertEqual(result["slots_without_on_time_completion"],3)
        self.assertEqual(result["physics_steps"],8)

    def test_exact_deadline_is_miss_next_release_is_available(self):
        rows = self.run_slots(2,lambda row:self.clock.approve(row,work=10))
        self.assertEqual([r["soft_miss"] for r in rows],[True,True])
        self.assertEqual([r["approval_miss"] for r in rows],[False,False])
        self.assertEqual(rows[-1]["release_qpc_ns"],10)

    def test_whole_period_wake_delay_skips_due_releases(self):
        self.clock.next_oversleep_ns=21
        rows = self.run_slots(4,self.clock.approve,lead=5)
        self.assertEqual([r["status"] for r in rows],["SKIPPED_WAKE"]*3+["APPROVED"])
        self.assertEqual(rows[-1]["release_qpc_ns"],35)
        self.assertEqual(summarize(rows)["attempted"],1)

    def test_hard_stop_retains_future_horizon(self):
        def stop(row):
            self.clock.ns += 250
            row.update(status="STOP",reason="host deadline",stop_category="host_timeout")
        rows = self.run_slots(4,stop)
        result = summarize(rows)
        self.assertEqual((result["first_timeout_slot"],result["hard_timeouts"],result["unattempted_after_stop"]),(1,1,3))
        self.assertEqual(result["slots_without_on_time_completion"],4)
        self.assertEqual(result["soft_miss_fraction_attempted"],1)
        self.assertEqual(result["physics_steps"],0)

    def test_startup_failure_preserves_all_slots(self):
        rows = timeline(3,10,0,None,clock=self.clock.now,sleep=self.clock.sleep,stopped="startup failed")
        self.assertEqual(summarize(rows)["counts"],{"UNATTEMPTED_AFTER_STOP":3})
        self.assertIsNone(summarize(rows)["soft_miss_fraction_attempted"])

    def test_stage_completeness_counts_rows_only_once(self):
        rows = self.run_slots(3,self.clock.approve)
        rows[0].update(dict.fromkeys(STAGES,10))
        rows[1].update(dict.fromkeys(STAGES[:3],9))
        rows[1][STAGES[-1]]=-1
        result=summarize(rows)
        self.assertEqual((result["complete_stage_rows"],result["stage_value_count"]),(1,7))
        self.assertEqual(result["metrics_ns"][STAGES[-1]]["n"],1)

    def test_nearest_rank_quantiles(self):
        self.assertEqual(quantiles(range(1,101)),{"n":100,"p50":50,"p95":95,"p99":99,"max":100})
        self.assertEqual(quantiles([]),{"n":0,"p50":None,"p95":None,"p99":None,"max":None})


class TelemetryTests(unittest.TestCase):
    stages = "PACE 1,40,30,20,10,100,300,220,50,80"
    meta = "PACE_META session=unit rows=1 overflow=0"
    roles = [f"role={role} fifo=1 scheduler=1 requested={p} assigned={p} effective={p} set_error=0 get_error=0"
             for role,p in (("supervisor",10),("dispatch",9),("ingress",9),("policy",8))]
    fixed = "service_decision seq=1 channel=fixed assigned=10 effective=10"

    def parse(self,*lines):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"raw.txt"
            path.write_text("\n".join(lines),encoding="utf-8")
            return telemetry(path,"unit")

    def test_correlates_single_sequence_and_roles(self):
        rows, meta, roles, decisions, errors = self.parse(*self.roles,self.fixed,self.stages,self.meta)
        self.assertEqual(errors,[])
        self.assertEqual(meta["rows"],1)
        self.assertEqual([rows[1][k] for k in STAGES],[40,30,20,10])
        self.assertEqual(roles["supervisor"]["assigned"],10)
        self.assertEqual(decisions,[{"assigned":10,"effective":10}])

    def test_duplicate_truncated_wrong_session_and_missing_priorities(self):
        rows, meta, _, _, errors = self.parse(self.stages,self.stages,"PACE 2,7","PACE_META session=other rows=2")
        self.assertEqual((rows,meta),({},{}))
        self.assertIn("duplicate stage sequence",errors)
        self.assertIn("malformed stage record",errors)
        self.assertIn("malformed or mismatched session metadata",errors)
        self.assertIn("fixed service decision priority missing or outside fixture",errors)

    def test_changed_effective_role_invalidates_readback(self):
        roles=[s.replace("effective=8","effective=7") for s in self.roles]
        _, _, recorded, _, errors = self.parse(*roles,self.fixed,self.stages,self.meta)
        self.assertEqual(recorded["policy"]["effective"],7)
        self.assertIn("policy FIFO priority snapshot missing or outside fixture",errors)


if __name__=="__main__":
    unittest.main()