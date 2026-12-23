"""Counterfactual model comparison; it does not claim scenarios are real."""
from __future__ import annotations
import math
from typing import Any

def validate_world(data: Any)->list[str]:
    errors=[]
    if not isinstance(data,dict): return ["world scenario must be a JSON object"]
    for field in ("scenario_id","title","model_family","interpretation"):
        if not isinstance(data.get(field),str) or not data[field].strip(): errors.append(f"{field} must be a non-empty string")
    if data.get("interpretation") not in {"baseline","counterfactual","theoretical_model"}: errors.append("interpretation must be baseline, counterfactual, or theoretical_model")
    assumptions=data.get("assumptions")
    if not isinstance(assumptions,dict) or not assumptions: errors.append("assumptions must be a non-empty object")
    else:
        for key,value in assumptions.items():
            if not isinstance(key,str) or not key.strip() or not (value is None or isinstance(value,(str,bool,int,float))): errors.append("assumptions must map non-empty names to scalar values"); break
            if isinstance(value,float) and not math.isfinite(value): errors.append(f"assumption {key} must be finite")
    for field in ("constraints","predictions","limitations"):
        values=data.get(field,[])
        if not isinstance(values,list) or (field=="limitations" and not values) or any(not isinstance(x,str) or not x.strip() for x in values): errors.append(f"{field} must be an array of non-empty strings")
    if data.get("interpretation")=="counterfactual" and not isinstance(data.get("baseline_id"),str): errors.append("counterfactual scenarios must identify baseline_id")
    return errors

def compare_worlds(baseline:dict[str,Any],alternative:dict[str,Any])->dict[str,Any]:
    left,right=validate_world(baseline),validate_world(alternative)
    if left or right: raise ValueError(f"invalid scenarios: baseline={left}; alternative={right}")
    if baseline["interpretation"]!="baseline": raise ValueError("first scenario must have interpretation='baseline'")
    if alternative.get("baseline_id")!=baseline["scenario_id"]: raise ValueError("alternative baseline_id does not match the baseline scenario_id")
    keys=sorted(set(baseline["assumptions"])|set(alternative["assumptions"]))
    diffs=[{"parameter":k,"baseline":baseline["assumptions"].get(k),"alternative":alternative["assumptions"].get(k),"changed":baseline["assumptions"].get(k)!=alternative["assumptions"].get(k)} for k in keys]
    return {"schema_version":"1.0","comparison_status":"assumption_diff_only","baseline_id":baseline["scenario_id"],"alternative_id":alternative["scenario_id"],"parameter_differences":diffs,"changed_parameter_count":sum(x["changed"] for x in diffs),"epistemic_boundary":"A changed assumption is not evidence that a counterfactual world is physically possible or instantiated."}
