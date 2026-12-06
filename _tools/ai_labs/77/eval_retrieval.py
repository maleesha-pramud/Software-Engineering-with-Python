"""Lab 2, step 1: which chunking finds the right section most often?"""
from evals import TEXT, retrieval_hit_rate
from retriever import chunk_fixed, chunk_sections

print("chunking               top-1   top-3")
for name, chunks in [("fixed 200 characters", chunk_fixed(TEXT, 200)),
                     ("fixed 500 characters", chunk_fixed(TEXT, 500)),
                     ("one per section", chunk_sections(TEXT))]:
    print(f"{name:<21}  {retrieval_hit_rate(chunks, 1):>5.0%}   {retrieval_hit_rate(chunks, 3):>5.0%}")
