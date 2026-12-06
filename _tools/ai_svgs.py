"""Build the AI Engineering track pictures. Usage: python _tools/ai_svgs.py"""
from svg_kit import Svg, MUTED

OUT = "AI Engineering Notes/Images/"


def track_map():
    s = Svg(900, 370, "The AI Engineering track grows out of Phases 1 to 4")
    s.text(115, 62, "You already have", bold=True, color=MUTED)
    for i, (t, sub) in enumerate([("Phase 1", "program"), ("Phase 2", "CS core"),
                                  ("Phase 3", "ship safely"), ("Phase 4", "own systems")]):
        s.box(30, 75 + i * 62, 170, 50, t, sub, color="grey")
    s.arrow(205, 200, 250, 200, None)
    parts = [("Part 1 · Learn from data", "69-71 · ML basics", "v3.1", "green"),
             ("Part 2 · Talk to an LLM", "72-74 · prompts, APIs", "v3.2", "blue"),
             ("Part 3 · Ground it", "75-77 · search, RAG, evals", "v3.3", "purple"),
             ("Part 4 · Let it act", "78-79 · agents, security", "v3.4", "orange"),
             ("Part 5 · Run it", "80-81 · cost, judgement", "v3.5", "teal"),
             ("Part 6 · Final project", "82 · ship it all", "v4.0", "yellow")]
    xs = [260, 475, 690, 690, 475, 260]
    ys = [75, 75, 75, 235, 235, 235]
    for (t, sub, tag, c), x, y in zip(parts, xs, ys):
        s.box(x, y, 190, 100, t, sub, "release " + tag, color=c)
    s.arrow(450, 125, 473, 125)
    s.arrow(665, 125, 688, 125)
    s.arrow(785, 175, 785, 233)
    s.arrow(690, 285, 667, 285)
    s.arrow(475, 285, 452, 285)
    s.note("Every Part adds one AI feature to Pagebound, built with the layers, cache, "
           "queue and tests you already know.")
    s.save(OUT + "ai-track-map.svg")


def se_bridge():
    rows = [("11 Unit Testing · 47 Integration Testing", "Evals: tests for AI answers", "77"),
            ("57 Caching", "Cache repeated LLM answers, save money", "74"),
            ("58 Message Queues", "Run slow AI jobs in the background", "74, 80"),
            ("59 Observability", "Trace tokens, cost and latency", "80"),
            ("45 Security · 46 OWASP Top 10", "Prompt injection and data leaks", "79"),
            ("19 Hash Tables · 22 Searching", "Vector search: find by meaning", "75"),
            ("44 API Design", "Tools an AI agent can call", "78")]
    s = Svg(880, 430, "What you learned becomes AI engineering")
    s.text(195, 62, "You learned (SE notes)", bold=True, color=MUTED)
    s.text(650, 62, "You'll use it for (AI notes)", bold=True, color=MUTED)
    for i, (a, b, n) in enumerate(rows):
        y = 74 + i * 46
        s.box(30, y, 330, 36, a, color="grey", size=12)
        s.box(440, y, 410, 36, f"{b}  ({n})", color="green", size=12)
        s.arrow(362, y + 18, 438, y + 18)
    s.note("AI engineering is mostly software engineering, plus one new part that "
           "doesn't always give the same answer.")
    s.save(OUT + "ai-se-bridge.svg")


def rules_vs_learning():
    s = Svg(820, 320, "Normal code vs machine learning")
    s.text(30, 70, "Normal programming", bold=True, anchor="start", color=MUTED)
    s.box(30, 80, 150, 56, "Rules", "you write them", color="blue")
    s.box(30, 144, 150, 36, "Data", color="grey")
    s.box(300, 100, 160, 64, "Program", "runs the rules", color="purple")
    s.box(590, 100, 190, 64, "Answers", "late / on time", color="yellow")
    s.arrow(182, 115, 298, 125)
    s.arrow(182, 160, 298, 145)
    s.arrow(462, 132, 588, 132)
    s.text(30, 205, "Machine learning", bold=True, anchor="start", color=MUTED)
    s.box(30, 215, 150, 36, "Data", color="grey")
    s.box(30, 259, 150, 36, "Answers", color="yellow")
    s.box(300, 222, 160, 64, "Training", "finds a pattern", color="green")
    s.box(590, 222, 190, 64, "Rules (a model)", "the computer wrote them", color="blue")
    s.arrow(182, 233, 298, 245)
    s.arrow(182, 277, 298, 265)
    s.arrow(462, 254, 588, 254)
    s.save(OUT + "ai-rules-vs-learning.svg")


def train_test():
    s = Svg(820, 300, "Keep some examples in a drawer")
    s.text(340, 66, "loans.csv · 2,000 past loans with answers", bold=True, color=MUTED)
    s.rect(40, 78, 480, 60, "green", rx=6)
    s.text(280, 113, "1,600 for training (80%)", bold=True)
    s.rect(520, 78, 120, 60, "yellow", rx=6)
    s.text(580, 106, "400 for testing", bold=True)
    s.text(580, 123, "in the drawer", size=11)
    s.box(670, 78, 120, 60, "new_loans.csv", "500, next month", color="purple")
    s.box(200, 190, 160, 56, "Learn", "model.fit(...)", color="green")
    s.box(500, 190, 160, 56, "Check", "model.score(...)", color="yellow")
    s.arrow(280, 140, 280, 188)
    s.arrow(580, 140, 580, 188)
    s.arrow(362, 218, 498, 218, "the model", dy=-8)
    s.arrow(730, 140, 662, 205, "final check", dx=52, dy=4)
    s.note("The model never trains on the drawer. So the drawer's score is an honest "
           "guess of how it does on loans it has never seen.")
    s.save(OUT + "ai-train-test.svg")


def overfit_chart():
    depths = ["1", "2", "3", "4", "6", "8", "12", "none"]
    train = [75.2, 75.2, 78.0, 78.9, 82.9, 85.6, 92.9, 96.6]
    test = [73.0, 73.0, 80.0, 79.2, 81.5, 78.8, 76.2, 74.5]
    s = Svg(820, 380, "More detail helps... until the tree starts memorizing")
    x0, y0, w, h = 90, 300, 640, 230          # plot area: bottom-left corner
    lo, hi = 60, 100
    X = lambda i: x0 + 30 + i * (w - 60) / (len(depths) - 1)
    Y = lambda v: y0 - (v - lo) / (hi - lo) * h
    s.rect(X(5) - 25, y0 - h, X(7) - X(5) + 45, h, "red", rx=0, width=0)
    s.text(X(6), y0 - h + 18, "memorizing zone", size=11, bold=True, color="red")
    for v in range(lo, hi + 1, 10):
        s.line(x0, Y(v), x0 + w, Y(v), color="#E3E7EB", width=1)
        s.text(x0 - 8, Y(v) + 4, f"{v}%", size=11, color=MUTED, anchor="end")
    s.line(x0, y0, x0 + w, y0, width=1.4)
    for i, d in enumerate(depths):
        s.text(X(i), y0 + 18, d, size=11, color=MUTED)
    s.text(x0 + w / 2, y0 + 38, "tree depth (max_depth)", size=11.5, color=MUTED)
    s.line(x0, Y(64.0), x0 + w, Y(64.0), color="grey", dash=True, width=1.5)
    s.text(x0 + w - 4, Y(64.0) - 6, "baseline: always 'on time' 64.0%", size=11,
           color=MUTED, anchor="end")
    for data, c, name in [(train, "blue", "train score"), (test, "orange", "test score")]:
        s.path("M" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(data)), c)
        for i, v in enumerate(data):
            s.circle(X(i), Y(v), 3.5, c)
        s.text(X(7) + 12, Y(data[-1]) + 4, f"{name} {data[-1]}%", size=11, bold=True,
               color=c, anchor="start")
    s.text(X(2), Y(80.0) - 12, "test 80.0%", size=11, bold=True, color="orange")
    s.save(OUT + "ai-overfit-chart.svg")


def decision_tree():
    s = Svg(820, 430, "The depth-3 tree, read as plain rules")
    s.box(290, 55, 240, 50, "Book over 578 pages?", color="blue")
    s.box(70, 150, 260, 50, "Over 411 pages AND exam season?", color="blue")
    s.box(500, 150, 250, 50, "Member was late before?", color="blue")
    s.box(40, 260, 120, 44, "LATE", color="red")
    s.box(200, 260, 120, 44, "ON TIME", color="green")
    s.box(450, 260, 120, 44, "Over 681 pages?", color="blue", size=11)
    s.box(660, 260, 120, 44, "LATE", color="red")
    s.arrow(350, 105, 220, 148, "no", dx=-12)
    s.arrow(470, 105, 610, 148, "yes", dx=12)
    s.arrow(150, 200, 100, 258, "yes", dx=-14)
    s.arrow(250, 200, 260, 258, "no", dx=14)
    s.arrow(580, 200, 510, 258, "no", dx=-14)
    s.arrow(670, 200, 720, 258, "yes", dx=14)
    s.box(400, 345, 100, 38, "LATE", color="red", size=11)
    s.box(520, 345, 100, 38, "ON TIME", color="green", size=11)
    s.arrow(490, 304, 455, 343, "yes", dx=-14)
    s.arrow(530, 304, 565, 343, "no", dx=14)
    s.note("Nobody wrote these rules. The tree found them in 1,600 examples.")
    s.save(OUT + "ai-decision-tree.svg")


def next_token():
    s = Svg(880, 330, "An LLM writes one token at a time")
    s.box(30, 110, 230, 70, "Text so far", "\"A detective solves", "a London ...\"",
          color="grey")
    s.box(320, 110, 130, 70, "LLM", "a huge trained", "pattern machine", color="purple")
    s.arrow(262, 145, 318, 145)
    s.arrow(452, 145, 508, 145)
    words = [("murder", .62), ("mystery", .21), ("case", .11), ("crime", .05),
             ("banana", .001)]
    s.text(640, 70, "Chances for the next token", bold=True, color=MUTED)
    for i, (wd, p) in enumerate(words):
        y = 84 + i * 34
        s.text(585, y + 17, wd, anchor="end")
        s.rect(595, y + 4, max(2, p * 360), 20, "orange" if i == 0 else "yellow", rx=3,
               width=1)
        s.text(600 + max(2, p * 360) + 6, y + 19, f"{p:.0%}" if p >= .01 else "0.1%",
               size=11, anchor="start", color=MUTED)
    s.path("M 640 260 C 640 300, 145 300, 145 184", color="green", dash=True)
    s.parts.append('<polygon points="145,182 140.5,192 149.5,192" fill="#2E8B57"/>')
    s.text(400, 300, "pick one (\"murder\"), add it to the text, and go round again",
           size=11.5, bold=True, color="green")
    s.text(780, 315, "numbers made up for the picture", size=10, color=MUTED, italic=True)
    s.save(OUT + "ai-next-token.svg")


def tokens():
    s = Svg(880, 305, "Tokens, and the context window")
    chips = ["Page", "bound", " lends", " classic", " books", " to", " members", "."]
    x = 40
    for c in chips:
        w = 18 + 8.5 * len(c)
        s.rect(x, 62, w, 34, "blue", rx=6)
        s.text(x + w / 2, 84, c.replace(" ", "␣"))
        x += w + 6
    s.text(x + 14, 84, "= 8 tokens (about 4 letters each)", anchor="start", bold=True,
           color=MUTED)
    s.text(440, 140, "Everything you send, and the answer, must fit in ONE window",
           bold=True, color=MUTED)
    parts = [("system rules", 110, "purple"), ("catalog", 230, "green"),
             ("chat history", 190, "yellow"), ("question", 80, "blue"),
             ("answer", 120, "orange")]
    x = 40
    for name, w, c in parts:
        s.rect(x, 155, w, 50, c, rx=4)
        s.text(x + w / 2, 185, name, bold=True)
        x += w
    s.rect(x, 155, 840 - x, 50, "grey", rx=4, dash=True)
    s.text((x + 840) / 2, 185, "free", color=MUTED)
    s.line(840, 145, 840, 215, color="red", width=2.5)
    s.text(836, 232, "the limit", anchor="end", size=11, bold=True, color="red")
    s.text(40, 262, "You pay per token, in and out.", anchor="start", bold=True)
    s.text(40, 284, "More tokens also means a slower answer.", anchor="start")
    s.save(OUT + "ai-tokens.svg")


def temperature():
    base = {"murder": .60, "mystery": .25, "case": .10, "crime": .05}
    s = Svg(880, 320, "Temperature: how bold the next-token pick is")
    for k, (t, label) in enumerate([(0, "temperature 0"), (1, "temperature 1"),
                                    (2, "temperature 2")]):
        if t == 0:
            ps = [1, 0, 0, 0]
        else:
            ws = [p ** (1 / t) for p in base.values()]
            ps = [w / sum(ws) for w in ws]
        x0 = 40 + k * 280
        s.text(x0 + 120, 66, label, bold=True)
        for i, (wd, p) in enumerate(zip(base, ps)):
            x = x0 + 20 + i * 56
            hgt = p * 150
            s.rect(x, 230 - hgt, 40, max(hgt, 1), "orange" if i == 0 else "yellow", rx=3,
                   width=1)
            s.text(x + 20, 226 - hgt, f"{p:.0%}", size=11, color=MUTED)
            s.text(x + 20, 248, wd, size=11)
    s.text(160, 276, "always the top word: steady", size=11.5, bold=True, color="green")
    s.text(440, 276, "chances as learned", size=11.5, bold=True, color="blue")
    s.text(720, 276, "flatter: more surprises", size=11.5, bold=True, color="red")
    s.note("Use temperature 0 for facts and code. Use higher values for ideas and stories.")
    s.save(OUT + "ai-temperature.svg")


def stateless():
    s = Svg(880, 360, "The model has no memory. Your app sends the whole chat every time.")
    s.text(220, 66, "Call 1", bold=True, color=MUTED)
    s.rect(60, 78, 320, 60, "grey", rx=8)
    s.box(75, 88, 290, 40, "user: My name is Nimal.", color="blue")
    s.text(220, 160, "→ reply: \"Hi Nimal!\"", size=11.5, color="green", bold=True)
    s.text(220, 196, "Call 2 (WRONG: new list)", bold=True, color="red")
    s.rect(60, 208, 320, 60, "red", rx=8, dash=True)
    s.box(75, 218, 290, 40, "user: What is my name?", color="blue")
    s.text(220, 290, "→ \"I don't know your name.\"", size=11.5, color="red", bold=True)
    s.text(650, 66, "Call 2 (RIGHT: send the history)", bold=True, color="green")
    s.rect(470, 78, 360, 200, "green", rx=8)
    msgs = [("system: You are Pagebound's librarian.", "purple"),
            ("user: My name is Nimal.", "blue"),
            ("assistant: Hi Nimal!", "yellow"),
            ("user: What is my name?", "blue")]
    for i, (m, c) in enumerate(msgs):
        s.box(485, 90 + i * 46, 330, 38, m, color=c, size=11.5)
    s.text(650, 300, "→ \"Your name is Nimal.\"", size=11.5, color="green", bold=True)
    s.note("The history list lives in YOUR code. It grows each turn, and so do the tokens.")
    s.save(OUT + "ai-stateless.svg")


for build in [track_map, se_bridge, rules_vs_learning, train_test, overfit_chart,
              decision_tree, next_token, tokens, temperature, stateless]:
    build()
