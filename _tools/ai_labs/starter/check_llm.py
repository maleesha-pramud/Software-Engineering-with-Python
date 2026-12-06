"""Check that your free AI key works. Usage: python check_llm.py"""
import llm

try:
    reply = llm.chat("Reply with exactly: Pagebound is online.", temperature=0)
except llm.LLMError as e:
    print("Not working yet:", e)
    raise SystemExit(1)
print("Model:", llm.MODEL)
print("Reply:", reply["text"].strip())
print(f"Tokens in: {reply['in_tokens']}, out: {reply['out_tokens']}, "
      f"time: {reply['ms']} ms")
