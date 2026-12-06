"""Lab 2: a safe way to call an LLM. Timeout + retry with backoff + cache + fallback."""
import hashlib, json, random, time
from llm import LLMError

RETRYABLE = ("429", "500", "502", "503", "timed out", "timeout")
FALLBACK = "Sorry, the librarian is busy right now. Please try again in a minute."


class ResilientLLM:
    def __init__(self, chat, timeout=10, tries=3, base_delay=1.0, sleep=time.sleep,
                 seed=None):
        self.chat, self.timeout, self.tries = chat, timeout, tries
        self.base_delay, self.sleep = base_delay, sleep
        self.rng = random.Random(seed)
        self.cache, self.hits = {}, 0

    def _key(self, messages, temperature):
        raw = json.dumps([messages, temperature], sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()

    def ask(self, messages, temperature=0):
        # 1. Cache: only steady answers (temperature 0) are safe to reuse. See note 57.
        key = self._key(messages, temperature)
        if temperature == 0 and key in self.cache:
            self.hits += 1
            return self.cache[key]
        for attempt in range(1, self.tries + 1):
            try:
                # 2. Timeout: never wait 60 s for an answer nobody will read.
                reply = self.chat(messages, temperature=temperature, timeout=self.timeout)
                if temperature == 0:
                    self.cache[key] = reply["text"]
                return reply["text"]
            except LLMError as e:
                if not any(code in str(e) for code in RETRYABLE) or attempt == self.tries:
                    break                                   # 4. give up politely
                # 3. Backoff with jitter: wait 1 s, 2 s, 4 s... plus a random bit (note 63).
                self.sleep(self.base_delay * 2 ** (attempt - 1) * (1 + self.rng.random()))
        return FALLBACK
