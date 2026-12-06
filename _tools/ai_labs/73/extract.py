"""Lab 2: a clear prompt, JSON mode, and validation with one retry."""
import json, re
import llm

GENRES = ["romance", "horror", "mystery", "science fiction", "adventure",
          "children", "classic", "philosophy"]

SYSTEM = f"""You turn messy book notes into one JSON object for a library database.

Rules:
- Keys: "title", "author", "genre", "pages". No other keys.
- "title": the book title in normal title case.
- "author": "First Last".
- "genre": exactly one of {GENRES}.
- "pages": a whole number, or null if the text doesn't say.
- Reply with the JSON object only. No other text.

Example input: "treasure island by r.l. stevenson, 292 pages, pirates!!"
Example output: {{"title": "Treasure Island", "author": "Robert Louis Stevenson", "genre": "adventure", "pages": 292}}"""


class BadBook(ValueError):
    pass


def parse_book(text):
    """Never trust model output: check it like user input (note 45)."""
    match = re.search(r"\{.*\}", text, re.S)       # ignore chat and ``` fences
    if not match:
        raise BadBook("no JSON object found")
    try:
        book = json.loads(match.group())
    except json.JSONDecodeError as e:
        raise BadBook(f"not valid JSON: {e}")
    if set(book) != {"title", "author", "genre", "pages"}:
        raise BadBook(f"wrong keys: {sorted(book)}")
    if not isinstance(book["title"], str) or not book["title"].strip():
        raise BadBook("title must be a non-empty string")
    if book["genre"] not in GENRES:
        raise BadBook(f"genre {book['genre']!r} is not one of {GENRES}")
    if book["pages"] is not None and not (isinstance(book["pages"], int)
                                          and 1 <= book["pages"] <= 5000):
        raise BadBook(f"pages must be a whole number 1-5000 or null, got {book['pages']!r}")
    return book


def extract(blurb, chat=llm.chat):
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": blurb}]
    for attempt in (1, 2):
        reply = chat(messages, temperature=0, json_mode=True)
        try:
            return parse_book(reply["text"])
        except BadBook as e:
            print(f"  attempt {attempt} rejected: {e}")
            # Show the model its mistake, and ask once more.
            messages += [{"role": "assistant", "content": reply["text"]},
                         {"role": "user", "content": f"That was invalid: {e}. "
                                                     "Reply with corrected JSON only."}]
    raise BadBook("gave up after 2 attempts: send to a librarian to fill in by hand")


if __name__ == "__main__":
    for blurb in [
        "NEW ARRIVAL!!! dracula - stoker, bram (1897). Our copy: 418 pp, paperback. "
        "Spooky Victorian vampire tale told through letters & diary entries.",
        "the time machine, hg wells. a traveller goes to the year 802,701.",
        "Recipe: 2 eggs, 1 cup flour, mix well.",
    ]:
        print(f"Blurb: {blurb[:60]}...")
        try:
            print("  saved:", extract(blurb))
        except BadBook as e:
            print("  NOT saved:", e)
