"""One simulated day of Pagebound traffic (seeded, so every run is the same)."""
import json, random
import app

QUESTIONS = [g["q"] for g in json.load(open("golden.json"))]


def run_day(settings, chat, seed=7):
    rng = random.Random(seed)
    app.SUMMARY_CACHE.clear()
    reviews = app.make_reviews()
    events = (["chat"] * 400 + ["page_view"] * 6000 + ["new_review"] * 30
              + ["agent"] * 300)
    rng.shuffle(events)
    for e in events:
        if e == "chat":                                  # one chat = 1 to 8 questions
            history = []
            for _ in range(rng.randint(1, 8)):
                q = rng.choice(QUESTIONS)
                answer = app.librarian(q, history, chat, settings)["text"]
                history += [{"role": "user", "content": q},
                            {"role": "assistant", "content": answer}]
        elif e == "page_view":                           # popular books get most views
            book = min(30, int(rng.paretovariate(1.2)))
            app.summarize(book, reviews[book], chat, settings)
        elif e == "new_review":
            reviews[rng.randint(1, 30)].append("Just finished it, and I loved the characters.")
        else:
            app.agent("Is Dracula in?", chat, settings)
