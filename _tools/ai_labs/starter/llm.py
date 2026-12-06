"""A tiny client for any OpenAI-compatible AI API. Standard library only.

Set these environment variables first (see Pagebound - Season 3):
  LLM_API_KEY   your free key
  LLM_BASE_URL  default: Google Gemini's OpenAI-compatible endpoint
  LLM_MODEL     default: gemini-2.5-flash
  EMBED_MODEL   default: gemini-embedding-001
"""
import json, os, pathlib, time, urllib.error, urllib.request

# Optional: read KEY=value lines from a .env file next to this one.
# Never commit .env: add it to .gitignore.
_env = pathlib.Path(__file__).with_name(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

BASE_URL = os.environ.get(
    "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "gemini-embedding-001")


class LLMError(Exception):
    pass


def _post(path, body, timeout=60):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        raise LLMError("LLM_API_KEY is not set. See Pagebound - Season 3.")
    req = urllib.request.Request(
        BASE_URL.rstrip("/") + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        raise LLMError(f"HTTP {e.code}: {e.read().decode()[:300]}") from None
    except (TimeoutError, urllib.error.URLError) as e:
        raise LLMError(f"network problem or timeout: {e}") from None


def chat(messages, temperature=1.0, max_tokens=None, json_mode=False, timeout=60):
    """Send a list of {"role": ..., "content": ...} messages.
    json_mode=True asks the API to reply with a JSON object (note 73).
    Returns {"text": ..., "in_tokens": ..., "out_tokens": ..., "ms": ...}."""
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    body = {"model": MODEL, "messages": messages, "temperature": temperature}
    if max_tokens:
        body["max_tokens"] = max_tokens
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    start = time.perf_counter()
    data = _post("/chat/completions", body, timeout=timeout)
    ms = round((time.perf_counter() - start) * 1000)
    usage = data.get("usage", {})
    return {"text": data["choices"][0]["message"]["content"] or "",
            "in_tokens": usage.get("prompt_tokens"),
            "out_tokens": usage.get("completion_tokens"),
            "ms": ms}


def embed(texts):
    """Turn a list of texts into a list of vectors (lists of numbers)."""
    data = _post("/embeddings", {"model": EMBED_MODEL, "input": list(texts)})
    return [item["embedding"] for item in data["data"]]
