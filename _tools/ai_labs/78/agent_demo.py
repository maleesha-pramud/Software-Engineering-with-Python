"""Lab 2: the same three bad days, now with the safe agent. Offline."""
import library
from agent import run_agent
from fake_llm import FakeLLM

print("--- Run 1: the model tries to reserve for member 42, without being asked.")
script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
          '{"tool": "reserve", "args": {"member_id": 42, "book_id": 6}}',
          '{"tool": "check_availability", "args": {"book_id": 6}}',
          '{"answer": "Dracula has 0 copies free right now (2 of 2 are on loan)."}']
answer = run_agent("Is Dracula in?", member_id=7, chat=FakeLLM(replies=script).chat,
                   confirm=lambda prompt: print(prompt + "n") or "n")
print("Answer:", answer)
print("Reservations now:", library.RESERVATIONS)

print("\n--- Run 2: the model keeps searching and never answers.")
looping = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "sea"}}'])
print("Answer:", run_agent("Any good books about the sea?", 7, chat=looping.chat))

print("\n--- Run 3: the model invents a book id, then corrects itself.")
script = ['{"tool": "check_availability", "args": {"book_id": 999}}',
          '{"tool": "search_catalog", "args": {"query": "Treasure"}}',
          '{"tool": "check_availability", "args": {"book_id": 17}}',
          '{"answer": "Treasure Island: all 3 copies are on loan right now."}']
print("Answer:", run_agent("Is Treasure Island in?", 7, chat=FakeLLM(replies=script).chat))

print("\n--- Run 4: the member asks to reserve. The code asks them to confirm.")
script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
          '{"tool": "reserve", "args": {"book_id": 6}}',
          '{"answer": "Done: Dracula is reserved for you. We will email you when it is ready."}']
answer = run_agent("Please reserve Dracula for me.", member_id=7,
                   chat=FakeLLM(replies=script).chat,
                   confirm=lambda prompt: print(prompt + "y") or "y")
print("Answer:", answer)
print("Reservations now:", library.RESERVATIONS)
