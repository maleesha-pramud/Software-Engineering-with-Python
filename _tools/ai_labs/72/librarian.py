"""Lab 2: a first Ask the Librarian. Usage: python librarian.py"""
import csv
import llm

books = list(csv.DictReader(open("books.csv")))
catalog = "\n".join(f"- {b['title']} by {b['author']} ({b['genre']}), "
                    f"copies: {b['copies']}" for b in books)

SYSTEM = f"""You are the librarian of Pagebound, a small library.
Only recommend books from this catalog. If a book is not in it, say so.
Keep answers to two sentences.

Catalog:
{catalog}"""

history = [{"role": "system", "content": SYSTEM}]   # fix 1: we keep the memory

def ask(question):
    history.append({"role": "user", "content": question})
    r = llm.chat(history, temperature=0)            # fix 2: steady answers
    history.append({"role": "assistant", "content": r["text"]})
    print(f"You: {question}\nLibrarian: {r['text'].strip()}")
    print(f"   [{r['in_tokens']} tokens in, {r['out_tokens']} out, {r['ms']} ms]\n")

ask("Hi! My name is Nimal and my favourite genre is horror.")
ask("What is my name? Suggest one book for me.")
ask("How many copies of Dracula do you have?")
ask("Do you have The Hunger Games?")
