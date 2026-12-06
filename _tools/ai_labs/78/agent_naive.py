"""Lab 1: the prototype agent. The model picks a tool; we run whatever it says.
Offline: a scripted fake model plays a model having a bad day."""
import json
import library
from fake_llm import FakeLLM

def naive_agent(question, chat, member_id):
    messages = [{"role": "system", "content": "Use tools by replying with JSON "
                 '{"tool": name, "args": {...}} or answer with {"answer": text}.'},
                {"role": "user", "content": question}]
    step = 0
    while True:                                          # no step limit
        step += 1
        reply = json.loads(chat(messages, temperature=0)["text"])
        if "answer" in reply:
            return reply["answer"]
        tool = getattr(library, reply["tool"])           # ANY function in library.py
        result = tool(**reply["args"])                   # args straight from the model
        print(f"step {step}: {reply['tool']}({reply['args']}) -> {result}")
        messages.append({"role": "user", "content": f"Tool result: {json.dumps(result)}"})
        if step == 5:
            print("...stopped by hand after 5 steps (it would go on forever)")
            return None

if __name__ == "__main__":                              # demo runs only when started directly
    print("--- Run 1: 'Is Dracula in?' The model reserves it without asking.")
    script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
              '{"tool": "reserve", "args": {"member_id": 42, "book_id": 6}}',
              '{"answer": "Done! I reserved Dracula for you."}']
    print(naive_agent("Is Dracula in?", FakeLLM(replies=script).chat, member_id=7))
    print("Reservations now:", library.RESERVATIONS, "(member 7 asked; member 42 got it)")

    print("\n--- Run 2: the model keeps searching and never answers.")
    looping = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "sea"}}'])
    naive_agent("Any good books about the sea?", looping.chat, member_id=7)

    print("\n--- Run 3: the model invents a book id.")
    bad = FakeLLM(replies=['{"tool": "check_availability", "args": {"book_id": 999}}'])
    try:
        naive_agent("Is book 999 in?", bad.chat, member_id=7)
    except Exception as e:
        print(f"CRASH: {type(e).__name__}: {e}")
