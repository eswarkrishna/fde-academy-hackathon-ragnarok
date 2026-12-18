"""Free language models behind one function, tried in order. LLM_CHAIN lists them as base_url|model|KEY_NAME.

The service works without any of them: the tools already hold the answer, so a model only routes and words it."""
import json
import os
import re
import time

_clients = {}
_resting = {}  # model -> time until which it is skipped after a rate limit
used = {"last": None}


def chain():
    return [m.split("|") for m in os.environ.get("LLM_CHAIN", "").split(",") if m.count("|") == 2]


def client(base_url, key):
    """One client per provider, kept, because opening a new one is slow on a small host."""
    from openai import OpenAI
    if (base_url, key) not in _clients:
        _clients[(base_url, key)] = OpenAI(base_url=base_url, api_key=key, max_retries=0)
    return _clients[(base_url, key)]


def prepare():
    """Opens the clients ahead of the first question. Makes no request, so it uses no quota."""
    for base_url, _, name in chain():
        if os.environ.get(name):
            client(base_url, os.environ[name])


def state():
    """Whether each model has a key and how long it rests, for /health. Never the key itself."""
    return {m[1]: "no key" if not os.environ.get(m[2]) else f"resting {wait:.0f} s" if (wait := _resting.get(m[1], 0) - time.time()) > 0 else "ready"
            for m in chain()}


def wait_hint(error):
    """Seconds a rate-limited provider asks us to wait, from its own message."""
    m = re.search(r"(?:try again|retry) in (?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)(ms|s))?", error)
    if not m or not any(m.groups()):
        return 20.0
    seconds = float(m.group(3) or 0) / (1000 if m.group(4) == "ms" else 1)
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + seconds + 0.3


def ask_json(system, user, max_tokens=900, budget=30):
    """The first model's JSON reply, or None when no model answers inside the time budget.
    When every model is resting after a rate limit, it waits for the first one to come back if that fits the budget."""
    end, failed = time.time() + budget, {}
    while True:
        ready = [(m, os.environ.get(m[2], "") if m[2] != "NONE" else "none") for m in chain()]
        ready = [(m, key) for m, key in ready if key and failed.get(m[1], 0) < 2]
        if not ready:
            return None
        now = time.time()
        awake = [x for x in ready if _resting.get(x[0][1], 0) <= now]
        if not awake:
            pause = min(_resting[m[1]] for m, _ in ready) - now
            if now + pause > end - 3:
                return None
            time.sleep(max(pause, 0.1))
            continue
        (base_url, model, _), key = awake[0]
        if end - now < 2:
            return None
        try:
            out = client(base_url, key).chat.completions.create(model=model, timeout=min(end - now, 12), temperature=0, max_tokens=max_tokens, response_format={"type": "json_object"},
                                                 messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
            found = re.search(r"\{.*\}", out.choices[0].message.content or "", re.S)
            reply = json.loads(found.group(0)) if found else None
            if isinstance(reply, dict):
                used["last"] = model
                return reply
            failed[model] = failed.get(model, 0) + 1
        except Exception as e:
            if "429" in str(e):
                _resting[model] = time.time() + wait_hint(str(e))
            else:
                failed[model] = failed.get(model, 0) + (2 if "401" in str(e) or "404" in str(e) else 1)
                _resting[model] = time.time() + 0.2
            print(f"{model}: {type(e).__name__}: {re.sub(r'org_[a-z0-9]+', 'org', str(e))[:230]}")
