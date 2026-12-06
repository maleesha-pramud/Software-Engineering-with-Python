"""Lab 2, step 1: wrap every model call and write one structured log line (note 59)."""
import json, uuid
from sim_model import cost


def traced(chat, log_file):
    def wrapper(messages, feature="unknown", **kw):
        r = chat(messages, **kw)
        log_file.write(json.dumps({
            "request_id": uuid.uuid4().hex[:8], "feature": feature, "model": r["model"],
            "in_tokens": r["in_tokens"], "out_tokens": r["out_tokens"], "ms": r["ms"],
            "cost": round(cost(r["model"], r["in_tokens"], r["out_tokens"]), 6)}) + "\n")
        return r
    return wrapper
