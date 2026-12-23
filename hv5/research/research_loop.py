"""Deterministic, traceable research question and search-plan generator."""
from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone
from typing import Any
from hv5.research.knowledge import validate_knowledge_record
DOMAINS={"physics","biology","mathematics","computer_science","chemistry","earth_science","interdisciplinary","other"}

def build_research_plan(request:Any)->dict[str,Any]:
    if not isinstance(request,dict): raise ValueError("research request must be a JSON object")
    topic=request.get("topic"); domain=request.get("domain")
    if not isinstance(topic,str) or not topic.strip(): raise ValueError("topic must be a non-empty string")
    if domain not in DOMAINS: raise ValueError("domain is not supported")
    records=request.get("knowledge_records",[])
    if not isinstance(records,list): raise ValueError("knowledge_records must be an array")
    for i,record in enumerate(records):
        errors=validate_knowledge_record(record)
        if errors: raise ValueError(f"knowledge_records[{i}] is invalid: {'; '.join(errors)}")
    hypotheses=request.get("candidate_hypotheses",[])
    if not isinstance(hypotheses,list) or any(not isinstance(x,str) or not x.strip() for x in hypotheses) or len(set(hypotheses))!=len(hypotheses): raise ValueError("candidate_hypotheses must be unique non-empty strings")
    limitations=list(dict.fromkeys(lim for rec in records for lim in rec["limitations"]))
    questions=[f"What observations or measurements would independently test: {topic.strip()}?",f"Which competing explanations could account for the available evidence about {topic.strip()}?",f"What result would count against the leading explanation of {topic.strip()}?"]
    if not records: questions.insert(0,f"What reliable primary sources and datasets exist for {topic.strip()}?")
    if limitations: questions.append("How can these evidence limitations be reduced: "+"; ".join(limitations[:3])+"?")
    if len(hypotheses)>1: questions.append("What observation would distinguish the competing candidate hypotheses?")
    queries=[f"{topic.strip()} {domain} review",f"{topic.strip()} {domain} primary data dataset",f"{topic.strip()} {domain} replication contradictory evidence"]
    canonical=json.dumps({"topic":topic.strip(),"domain":domain,"knowledge_records":records,"candidate_hypotheses":hypotheses},sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    digest=hashlib.sha256(canonical).hexdigest()
    return {"schema_version":"1.0","attempt_id":digest[:16],"created_at":datetime.now(timezone.utc).isoformat(),"status":"planned_not_executed","topic":topic.strip(),"domain":domain,"input_sha256":digest,"knowledge_record_ids":[r["record_id"] for r in records],"questions":[{"question_id":f"Q{i:03d}","text":q,"status":"open"} for i,q in enumerate(questions,1)],"search_plan":[{"query_id":f"S{i:03d}","query":q,"status":"proposed_not_executed"} for i,q in enumerate(queries,1)],"candidate_hypotheses":[{"hypothesis_id":f"H{i:03d}","statement":h,"status":"unverified","required_test":"Specify a measurable prediction and predeclared rejection criterion."} for i,h in enumerate(hypotheses,1)],"evidence_gaps":limitations or ["No sourced knowledge records supplied; retrieve primary evidence before assessing hypotheses."],"event_log":[{"event":"request_validated"},{"event":"questions_generated","count":len(questions)},{"event":"search_plan_created","count":len(queries),"execution":"not_executed"}],"epistemic_boundary":"This generates questions and proposed searches; it does not search the web, establish facts, endorse hypotheses, or claim discovery."}
