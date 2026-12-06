"""Lab 2: AI for the fuzzy part (understanding the member), a rule for the exact part."""
import json, timeit
from fake_llm import FakeLLM
from fees import late_fee

EXTRACT = ('From the member\'s message, reply with JSON only: '
           '{"days_late": int, "childrens_item": bool}')


def answer(message, chat):
    reply = chat([{"role": "system", "content": EXTRACT},
                  {"role": "user", "content": message}], temperature=0, json_mode=True)
    facts = json.loads(reply["text"])                         # validate it, as in note 73
    days, child = int(facts["days_late"]), bool(facts["childrens_item"])
    return f"Your late fee is {late_fee(days, child) / 100:.2f} dollars."


fake = FakeLLM(replies=['{"days_late": 9, "childrens_item": false}',
                        '{"days_late": 40, "childrens_item": false}',
                        '{"days_late": 12, "childrens_item": true}'])
for msg in ["I brought Emma back about a week and two days late, what do I owe?",
            "Treasure Island was over a month late. Like 40 days.",
            "My son's dinosaur book is 12 days late, sorry!"]:
    print(f"{msg}\n  -> {answer(msg, fake.chat)}")

n = 100_000
seconds = timeit.timeit(lambda: late_fee(9), number=n)
print(f"\nlate_fee() alone: {seconds / n * 1e6:.2f} microseconds a call, free, exact, testable")
