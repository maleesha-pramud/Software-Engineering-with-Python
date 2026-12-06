"""The Big Idea: a book as a list of numbers. Here we score two things by hand."""
import math

#                 scary  adventure   (0 = not at all, 10 = very)
books = {"Dracula":            [9, 4],
         "Frankenstein":       [8, 3],
         "Treasure Island":    [3, 9],
         "Moby-Dick":          [4, 8],
         "Emma":               [0, 1]}

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    size = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / size

for title, vec in books.items():
    print(f"Dracula vs {title:<16} {cosine(books['Dracula'], vec):.3f}")
