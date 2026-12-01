"""Describe cross-runtime differences alongside independent within-runtime repeat checks."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from struct import pack

from experiments.matched_native import dump


def compare(host, native):
    def load(p): return json.loads((p/"results.json").read_bytes())
    h,n=load(host),load(native)
    if len(h["trials"])!=80 or len(n["trials"])!=80:
        raise ValueError("expected both complete 80-transfer studies")
    inputs=("direction","offset_m_s","repeat","arm")
    by=lambda t:tuple(t[k] for k in inputs)
    fields=Counter()
    all_exact=all_pairs=state_matches=initial_matches=0
    largest=0.
    groups=[]
    repeat_hashes={}
    first=None
    with gzip.open(host/"cycles.jsonl.gz","rt") as a, gzip.open(native/"cycles.jsonl.gz","rt") as b:
        for x,y in zip(h["trials"],n["trials"],strict=True):
            if by(x)!=by(y) or x["attempted"]!=y["attempted"]:
                raise ValueError("unmatched trials")
            commands=hashlib.sha256()
            exact=0; maximum=0.
            for seq in range(1,x["attempted"]+1):
                l,r=json.loads(next(a)),json.loads(next(b))
                if by(l)!=by(r) or by(r)!=by(y) or l["seq"]!=seq or r["seq"]!=seq:
                    raise ValueError("unmatched frame")
                for j,(u,v) in enumerate(zip(l["applied"],r["applied"],strict=True)):
                    raw=pack(">d",float(v))
                    same=pack(">d",float(u))==raw
                    commands.update(raw)
                    all_pairs+=1
                    exact+=same
                    absolute=abs(u-v)
                    maximum=max(maximum,absolute)
                    if not same and first is None:
                        def normalize(obs):
                            return {k:value for k,value in obs.items() if k not in ("session_id","host_sent_monotonic_ns")}
                        first={"case":by(y),"seq":seq,"joint":("left","right")[j],"host":u,"qnx":v,
                               "identical_observation_except_session_clocks":normalize(l["observation"])==normalize(r["observation"])}
            full=x["final_state_sha256"]==y["final_state_sha256"]
            initial=x["initial_state_sha256"]==y["initial_state_sha256"]
            all_exact+=exact;largest=max(maximum,largest);state_matches+=full;initial_matches+=initial
            for k,val in x.items():
                if isinstance(val,float) and isinstance(y[k],float):
                    fields[k]=max(fields[k],abs(y[k]-val))
            repeat_key=(y["direction"],y["offset_m_s"],y["arm"])
            signature=(commands.hexdigest(),y["final_state_sha256"])
            if repeat_key in repeat_hashes and repeat_hashes[repeat_key]!=signature:
                raise ValueError("native repeats differ in command bits or final state")
            repeat_hashes[repeat_key]=signature
            groups.append({**{k:y[k] for k in inputs},"exact_command_values":exact,
                           "max_abs_command_difference":maximum,"final_state_hash_equal":full})
        if next(a,None) or next(b,None):
            raise ValueError("unexpected trailing records")
    x_rules=[(v["direction"],v["offset_m_s"],v["repeat"],v["baseline"],v["rules"],v["combined"])
             for v in h["paired_comparisons"]]
    n_rules=[(v["direction"],v["offset_m_s"],v["repeat"],v["baseline"],v["rules"],v["combined"])
             for v in n["paired_comparisons"]]
    record={"mode":"post hoc cross-runtime comparison","strict_bit_identity":"PASS" if all_exact==all_pairs else "FAIL",
            "native_repeat_commands_and_final_states":"PASS","matched_native_repeat_pairs":len(repeat_hashes),
            "exact_command_values":all_exact,"different_command_values":all_pairs-all_exact,
            "total_command_values":all_pairs,"max_abs_command_difference":largest,
            "identical_initial_states":initial_matches,"identical_cross_mode_final_states":state_matches,
            "first_command_difference":first,"identical_combined_criteria":x_rules==n_rules,
            "maximum_absolute_metric_differences":dict(fields),"by_case":groups}
    dump(native/"cross-runtime.json",record)
    print(record["strict_bit_identity"],"strict cross-runtime identity;",len(repeat_hashes),"native repeat pairs exact")
    if not record["identical_combined_criteria"] or initial_matches!=80:
        raise ValueError("scientific contrast calls or starting states differ")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("host",type=Path);p.add_argument("native",type=Path)
    a=p.parse_args()
    compare(a.host,a.native)
