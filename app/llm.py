"""Free language models behind one function, tried in order. LLM_CHAIN lists them as base_url|model|KEY_NAME.

The service works without any of them: the tools already hold the answer, so a model only routes and words it."""
import json
import os
import re
import time

_resting = {}  # model -> time until which it is skipped after a rate limit
used = {"last": None}


def chain():
    return [m.split("|") for m in os.environ.get("LLM_CHAIN", "").split(",") if m.count("|") == 2]


def ask_json(system, user, max_tokens=900, budget=35):
    """The first model's JSON reply, or None when no model answers inside the time budget."""
    from openai import OpenAI
    end = time.time() + budget
    for base_url, model, key_name in chain():
        key = os.environ.get(key_name, "") if key_name != "NONE" else "none"
        left = end - time.time()
        if not key or left < 3 or _resting.get(model, 0) > time.time():
            continue
        try:
            client = OpenAI(base_url=base_url, api_key=key, timeout=min(left, 25), max_retries=0)
            out = client.chat.completions.create(model=model, temperature=0, max_tokens=max_tokens, response_format={"type": "json_object"},
                                                 messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            found = re.search(r"\{.*\}", out.choices[0].message.content or "", re.S)
            reply = json.loads(found.group(0)) if found else None
            if isinstance(reply, dict):
                used["last"] = model
                return reply
        except Exception as e:
            if "429" in str(e):
                _resting[model] = time.time() + 60
            print(f"{model}: {type(e).__name__}: {str(e)[:160]}")
    return None
