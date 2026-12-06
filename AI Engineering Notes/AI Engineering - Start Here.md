---
title: AI Engineering - Start Here
tags: [software-engineering, ai-engineering, index]
aliases: [AI Engineering, AI Track, AI Engineering Home, Path to AI Engineering]
---

# AI Engineering - Build With AI

← [[Phase 4 - Start Here|Phase 4]] · [[Software Engineering Roadmap#Recommended Study Order|Roadmap]] · **Next:** [[Pagebound - Season 3]] →

> [!abstract] Your goal
> By the end of this track, you can **build, test and run software that uses AI**: train a simple model, call a large language model safely, make it answer from your own data, measure whether it's right, and keep its cost under control. That's the work of an **AI Engineer**: a software engineer who can put AI into a real product, and be trusted with it.

This track follows the [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|AI and Machine Learning Engineering Path]] in the roadmap. It is a **specialty**, so the roadmap suggests you start it after a year or two of general work. But if AI is why you're learning, you can start once [[Phase 3 - Start Here|Phase 3]] is done, and take it alongside [[Phase 4 - Start Here|Phase 4]]. The notes take about 4 to 6 months at 8 to 10 hours a week.

![[ai-track-map.svg]]

## Why This Belongs in a Software Engineering Course

Most of the work in a real AI product is **not** the model. It's data, APIs, tests, security, cost and monitoring: things you already learned. AI adds one new kind of part, one that **doesn't always give the same answer**. Learning to build reliable software around that part is the whole job.

![[ai-se-bridge.svg]]

> [!tip] What's different from Phases 3 and 4
> Before, a test either passed or failed. With AI, the same input can give different outputs, and "right" can be a matter of degree. So in this track you'll measure **how often** something is right (a score), not just **whether** it is. You'll write tests that check meaning, not exact words.

## How These Notes Teach

Every note works the way Phases 3 and 4 do, and you keep growing one system.

```mermaid
flowchart LR
    A[Incident Card: a real problem] --> B[Break it: see it for yourself]
    B --> C[Why it happened: picture and simple words]
    C --> D[Fix it: measure again]
    D --> E[Boss check: tag a release]
```

## Your Story: Pagebound, Season 3

Pagebound now runs for four libraries. Members want more than search by title. They want *"books like this one"*, search that understands what they **mean**, and a librarian they can chat with at midnight. Your boss wants all of it, without wrong answers, leaked data, or a surprise bill. Set up once in [[Pagebound - Season 3]].

## The Notes, in Order

> [!info] This is the pilot
> Notes **69** and **72** are written. The others are planned, and will be written after your feedback on the pilot. Names without links aren't written yet.

### Part 1 - Learn from data
*No AI key needed. Everything runs on your computer.*
- [ ] [[69 How Machines Learn]]: let the computer find the rules, and catch it memorizing
- [ ] 70 Evaluating Models: why accuracy can lie, and what to measure instead
- [ ] 71 Embeddings and Similarity: turn books into numbers, and find "books like this" · **v3.1**

### Part 2 - Talk to an LLM
- [ ] [[72 How LLMs Work]]: tokens, temperature, memory, and why it makes things up
- [ ] 73 Prompts and Structured Output: get JSON your code can trust
- [ ] 74 LLM Calls in Production: timeouts, retries, rate limits and caching · **v3.2**

### Part 3 - Ground it in your data
- [ ] 75 Vector Search: find by meaning, fast
- [ ] 76 RAG, Ask the Librarian: answer from your own documents
- [ ] 77 Evals: a test suite for answers that change · **v3.3**

### Part 4 - Let it act
- [ ] 78 Tool Use and Agents: let the model call your API, safely
- [ ] 79 AI Security: prompt injection and data privacy · **v3.4**

### Part 5 - Run it
- [ ] 80 Cost, Latency and AI Observability: watch tokens like you watch requests
- [ ] 81 When Not to Use AI: rules vs ML vs LLM, and fine-tuning · **v3.5**

### Part 6 - Put it all together
- [ ] 82 AI Final Project: RAG + evals + monitoring + a cost report · **v4.0**

## Tools to Install

| Tool | For | Where to get it |
|---|---|---|
| **Python 3.10 or newer** | All labs | [python.org](https://www.python.org/downloads/) |
| **scikit-learn** (brings numpy) | Part 1 | Run `python -m pip install scikit-learn` |
| **pytest** | Evals and tests | Run `python -m pip install pytest` |
| **A free AI key** | Parts 2 to 6 | Google AI Studio, Groq or OpenRouter. See [[Pagebound - Season 3]] |
| **Git** | Releases | You have it from Phase 3 |

> [!warning] A key is a password
> Your AI key lets anyone spend your free quota, or your money if you add a card. Keep it in a `.env` file that's in `.gitignore`. Never paste it into code, notes or chats. This is the secrets rule from [[45 Security Fundamentals]].

## The Math You'll Need

You need much less math than people say. Each note explains the math it uses, with a picture.

| Idea | Where you meet it | Roadmap card |
|---|---|---|
| Averages, percentages, chance | 69, 70 | [[Software Engineering Roadmap#Probability and Statistics\|Probability and Statistics]] |
| Vectors and distance | 71, 75 | [[Software Engineering Roadmap#Linear Algebra\|Linear Algebra]] |
| "Go downhill to reduce error" | 70 (an intuition only) | [[Software Engineering Roadmap#Calculus\|Calculus]] |

If you later want to train big models yourself (an **ML Engineer** or **research** path), go deeper with the resources on the [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|roadmap card]].
