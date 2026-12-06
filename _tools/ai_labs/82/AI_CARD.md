# AI feature card: Ask the Librarian

**What it does:** answers members' questions about library rules, from the handbook, with citations.
**What it doesn't do:** compute fees (a rule does, `fees.py`), or reserve books (the agent does, with the member's "yes").

| | |
|---|---|
| Model | `LLM_MODEL` from `.env`, temperature 0 |
| Data sent to the provider | the question and the top 3 handbook sections. No member data at all |
| Tools it may use | none (least privilege) |
| Retrieval quality | right section in top 3: 100%, top 1: 86% (14 golden questions) |
| Answer quality | (run `eval_rag.py` with your key, and write the score here) |
| Cost and speed | whole AI bill about $130 a month; librarian p95 about 4.6 s (simulated day, example prices) |
| When the provider fails | not wired yet: wrap the call in note 74's retries and fallback (stretch goal) |
| Security | answers only from the staff-edited handbook; citations checked; logs hold tokens, not prompts |
| Known limits | English only; only knows the handbook; may say "I don't know" when the words differ from the handbook's |
| Owner, and how to report a problem | (your name) · open an issue with the trace's request id |
