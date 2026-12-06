"""Build the pictures for the Phase 3 Pagebound labs. Usage: python _tools/p3_svgs.py"""
from svg_kit import Svg, MUTED

OUT = "Phase 3 Notes/Images/"


# ---------- Part 1: Understand the machine (35-38) ----------

def float_money():
    s = Svg(860, 300, "Why 3 x 0.10 isn't 0.30 for a computer")
    s.box(40, 70, 230, 60, "You write", "0.10", color="yellow")
    s.box(315, 70, 500, 60, "The CPU stores (binary, 52 digits)",
          "0.0001100110011001100110011001100110011...  cut off here", color="red")
    s.arrow(272, 100, 313, 100)
    s.text(565, 160, "the closest it can get: 0.1000000000000000055511151231257827...",
           size=11.5, color=MUTED)
    s.rect(40, 190, 370, 64, "red", rx=8)
    s.text(225, 216, "floats:  3 x 0.10 = 0.30000000000000004", bold=True, size=12.5)
    s.text(225, 238, "owed - paid != 0, so Sam stays blocked", size=11.5, color=MUTED)
    s.rect(450, 190, 370, 64, "green", rx=8)
    s.text(635, 216, "whole cents:  3 x 10 = 30", bold=True, size=12.5)
    s.text(635, 238, "integers are exact: 30 - 30 = 0", size=11.5, color=MUTED)
    s.note("Like 1/3 = 0.3333... in decimal, 1/10 never ends in binary.")
    s.save(OUT + "p3-float-money.svg")


def two_servers():
    s = Svg(880, 330, "Two servers, one port: who answers?")
    s.box(40, 120, 160, 60, "tryit.py", "GET /health", color="yellow")
    s.box(330, 60, 220, 70, "Old server.py", "process 35080", "no /health code", color="red")
    s.box(330, 190, 220, 70, "New server.py", "process 45648", "has /health", color="green",
          dash=True)
    s.arrow(202, 140, 328, 100, "every request", dy=-10)
    s.arrow(202, 160, 328, 222, "never", dash=True, label_color="red", dx=10, dy=10)
    s.text(440, 290, "both LISTENING on 127.0.0.1:8000", size=11.5, bold=True, color=MUTED)
    s.box(630, 60, 210, 70, "404 not found", "\"but I added it!\"", color="red")
    s.arrow(552, 95, 628, 95)
    s.box(630, 190, 210, 70, "The OS knows", "netstat -ano / lsof -i", "then stop by PID",
          color="blue")
    s.note("On Windows both can bind the port. On Linux and macOS the second one fails to start.")
    s.save(OUT + "p3-two-servers.svg")


def leak_chart():
    s = Svg(820, 340, "Memory after N requests: leaky list vs counter + deque")
    x0, y0, w, h = 110, 270, 620, 200
    s.line(x0, y0, x0 + w, y0, color=MUTED)
    s.line(x0, y0, x0, y0 - h, color=MUTED)
    for i, mb in enumerate([0, 10, 20, 30, 40]):
        y = y0 - mb * 5
        s.text(x0 - 10, y + 4, f"{mb} MB", size=11, anchor="end", color=MUTED)
    leak = [0, 8.0, 16.0, 24.0, 32.1, 40.0]
    flat = [0, 0.2, 0.2, 0.2, 0.2, 0.2]
    for i in range(6):
        x = x0 + i * w / 5
        s.text(x, y0 + 20, f"{i * 20}k", size=11, color=MUTED)
    pts = lambda vals: " ".join(f"{x0 + i * w / 5:.0f},{y0 - v * 5:.0f}" for i, v in enumerate(vals))
    s.path("M " + pts(leak).replace(" ", " L "), color="#c0392b", width=3)
    s.path("M " + pts(flat).replace(" ", " L "), color="#2e8b57", width=3)
    s.text(x0 + w - 10, y0 - 40 * 5 - 10, "list of every request: 40 MB", size=12, bold=True,
           anchor="end", color="red")
    s.text(x0 + w - 10, y0 - 12, "Counter + deque(maxlen=1000): 0.2 MB", size=12, bold=True,
           anchor="end", color="green")
    s.note("Real output of leak_check.py, measured with tracemalloc.")
    s.save(OUT + "p3-leak-chart.svg")


PART1 = [float_money, two_servers, leak_chart]
for build in PART1:
    build()


# ---------- Part 2: Work like a professional (39-41) ----------

def review_edges():
    s = Svg(880, 320, "Reading a diff vs running it")
    s.box(40, 70, 360, 60, "Read the diff", "tidy, short, looks right", color="grey")
    s.box(40, 160, 360, 60, "Quick approve", "3 bugs go to members", color="red")
    s.arrow(220, 132, 220, 158)
    s.box(480, 70, 360, 60, "Run the branch, try the edges", "return twice, unknown id",
          color="blue")
    rows = [("return twice", "4 of 3 copies"), ("unknown loan", "crash"),
            ("f-string SQL", "injection risk")]
    for i, (t, r) in enumerate(rows):
        y = 150 + i * 40
        s.rect(480, y, 360, 32, "orange", rx=6, width=1)
        s.text(496, y + 21, t, anchor="start", size=12, bold=True)
        s.text(824, y + 21, r, anchor="end", size=12)
    s.arrow(660, 132, 660, 148)
    s.note("Labelled comments (blocking, suggestion, praise) tell the author what matters.")
    s.save(OUT + "p3-review-edges.svg")


def snapshot_net():
    s = Svg(880, 350, "Refactor with a safety net: snapshot, small step, compare")
    steps = [("Snapshot", "save 11 answers", "teal"), ("Small step", "one change", "blue"),
             ("Compare", "11 of 11 the same?", "purple"), ("Commit", "next step", "green")]
    for i, (t, sub, c) in enumerate(steps):
        s.box(40 + i * 210, 80, 170, 60, t, sub, color=c)
        if i:
            s.arrow(40 + i * 210 - 38, 110, 40 + i * 210 - 2, 110)
    s.path("M 755 142 C 755 200, 335 200, 335 144", width=2)
    s.text(420, 200, "repeat", size=11.5, color=MUTED)
    s.box(480, 240, 220, 50, "Different?", "undo that one step", color="red")
    s.arrow(545, 142, 590, 238, dash=True)
    s.box(80, 240, 330, 50, "One big change, no snapshot", "every book page became 404",
          color="red", dash=True)
    s.note("snapshot.py is a characterization test: it records what the code does today.")
    s.save(OUT + "p3-snapshot-net.svg")


PART2 = [review_edges, snapshot_net]
for build in PART2:
    build()


# ---------- Part 3: Design software that lasts (42-44) ----------

def notifier_split():
    s = Svg(880, 330, "One class, two jobs vs a service with a notifier passed in")
    s.text(220, 62, "Before: Store.borrow() also sends email", bold=True)
    s.box(60, 80, 320, 60, "Store.borrow()", "save the loan + send email", color="red")
    s.box(60, 175, 320, 50, "Mail server down", "loan undone, 4.5 s wait", color="red", dash=True)
    s.arrow(220, 142, 220, 173)
    s.text(650, 62, "After: each class has one job", bold=True)
    s.box(520, 80, 260, 50, "LoanService", "the borrowing rules", color="blue")
    s.box(470, 175, 160, 50, "Store", "saves loans", color="teal")
    s.box(650, 175, 190, 50, "a notifier", "passed in", color="purple")
    s.arrow(600, 132, 550, 173)
    s.arrow(700, 132, 745, 173)
    for i, (t, c) in enumerate([("EmailNotifier", "purple"), ("LogNotifier", "purple"),
                                ("FakeNotifier (tests)", "green")]):
        s.rect(470 + i * 125, 250, 118, 34, c, rx=6, width=1)
        s.text(529 + i * 125, 272, t, size=10.5)
    s.note("S: one reason to change. D: depend on 'a notifier', not on smtplib.")
    s.save(OUT + "p3-notifier-split.svg")


def strategy_registry():
    s = Svg(880, 320, "Shotgun surgery vs one policy per kind")
    s.text(220, 62, "Before: rules spread over chains", bold=True)
    for i, (t, sub) in enumerate([("can_borrow()", "book, dvd, audiobook"),
                                  ("loan_days()", "book 14, dvd 7, else crash"),
                                  ("fines (soon)", "another chain...")]):
        s.box(60, 78 + i * 64, 320, 50, t, sub, color="red" if i == 1 else "grey")
    s.text(650, 62, "After: a registry of policies", bold=True)
    s.box(520, 78, 260, 46, "POLICIES[kind]", "one lookup", color="blue")
    for i, (t, sub, c) in enumerate([("BookPolicy", "14 days", "teal"), ("DvdPolicy", "7 days", "teal"),
                                     ("MagazinePolicy", "can't borrow", "teal"),
                                     ("AudiobookPolicy", "21 days, own file", "green")]):
        x = 470 + (i % 2) * 190
        y = 150 + (i // 2) * 62
        s.box(x, y, 175, 50, t, sub, color=c)
    s.arrow(650, 126, 650, 148)
    s.note("A new kind is a new class in a new file. No old code changes (the Open/Closed idea).")
    s.save(OUT + "p3-strategy-registry.svg")


def api_v1():
    s = Svg(880, 330, "The same search, before and after version 1")
    s.text(220, 62, "GET /search?q=Book", bold=True)
    s.rect(50, 76, 340, 160, "red", rx=8)
    for i, line in enumerate(["[[5, 'Dune (audiobook)', 2],", " [6, 'Book 0001', 1],",
                              " [7, 'Book 0002', 1],", " ... 5,001 rows ...]", "",
                              "118,936 bytes"]):
        s.text(70, 102 + i * 22, line, size=12, anchor="start", bold=(i == 5))
    s.text(650, 62, "GET /v1/books?q=Book&limit=20", bold=True)
    s.rect(470, 76, 370, 160, "green", rx=8)
    for i, line in enumerate(['{"items": [{"id": 5, "title": ...,', '           "available": 2,',
                              '           "kind": "audiobook"}, ...20],', ' "total": 5001,',
                              ' "next": "/v1/books?...offset=20"}', "1,400 bytes"]):
        s.text(490, 102 + i * 22, line, size=12, anchor="start", bold=(i == 5))
    s.text(220, 262, "errors: {\"error\": \"...\"} or {\"result\": \"...\"}", size=11.5, color=MUTED)
    s.text(655, 262, "errors: {\"error\": {\"code\": ..., \"message\": ...}}", size=11.5, color=MUTED)
    s.note("Old routes stay exactly as they were (snapshot: 11 of 11). New callers use /v1.")
    s.save(OUT + "p3-api-v1.svg")


PART3 = [notifier_split, strategy_registry, api_v1]
for build in PART3:
    build()


# ---------- Part 4: Secure, test and ship (45-49) ----------

def access_checks():
    s = Svg(880, 340, "Two questions on every request, and passwords nobody can read")
    s.box(30, 70, 170, 50, "GET /v1/members/", "alex/loans", color="grey")
    s.box(250, 70, 170, 50, "Who are you?", "a valid token?", color="blue")
    s.box(470, 70, 170, 50, "Are you allowed?", "alex, or an admin?", color="blue")
    s.box(690, 70, 160, 50, "200", "Alex's loans", color="green")
    s.arrow(202, 95, 248, 95)
    s.arrow(422, 95, 468, 95, "yes")
    s.arrow(642, 95, 688, 95, "yes")
    s.box(250, 160, 170, 44, "401 not_logged_in", color="red")
    s.box(470, 160, 170, 44, "403 not_yours", color="red")
    s.arrow(335, 122, 335, 158, "no", dx=14, dy=4)
    s.arrow(555, 122, 555, 158, "no", dx=14, dy=4)
    s.text(140, 252, "Stored password:", bold=True)
    s.box(240, 230, 120, 44, "pass123", color="red")
    s.box(410, 230, 150, 44, "scrypt + salt", "37 ms, on purpose", color="purple")
    s.box(610, 230, 240, 44, "scrypt$8eb28b6b...$7b32...", color="green", size=11)
    s.arrow(362, 252, 408, 252)
    s.arrow(562, 252, 608, 252)
    s.note("Authentication = who are you (401). Authorization = are you allowed (403).")
    s.save(OUT + "p3-access-checks.svg")


def real_server_test():
    s = Svg(880, 330, "What each kind of test actually touched")
    s.text(110, 70, "Unit test", bold=True)
    s.text(110, 150, "Integration test", bold=True)
    s.box(230, 45, 150, 46, "sessions.end()", color="green")
    s.text(480, 72, "passes: the logic is right", size=11.5, color=MUTED)
    steps = [("HTTP DELETE", "grey"), ("Handler", "red"), ("route()", "grey"), ("sessions.end()", "green")]
    for i, (name, c) in enumerate(steps):
        s.box(230 + i * 160, 125, 140, 46, name, color=c)
        if i:
            s.arrow(230 + i * 160 - 18, 148, 230 + i * 160 - 2, 148)
    s.text(460, 196, "no do_DELETE: 501, the request never gets further", size=11.5, color="#C94343")
    s.rect(60, 225, 760, 50, "blue", rx=8, dash=True)
    s.text(440, 246, "fixture: the real server.py, on a free port (bind to port 0),", size=12)
    s.text(440, 264, "with its own database (DB_PATH), started once, stopped at the end", size=12)
    s.note("Every piece passed alone. Only a real request found the gap between them.")
    s.save(OUT + "p3-real-server-test.svg")


def container_fixes():
    s = Svg(880, 320, "Pagebound in a container: three problems, three fixes")
    s.text(230, 64, "What went wrong", bold=True)
    s.text(650, 64, "The fix", bold=True)
    rows = [("listens on 127.0.0.1", "only the container itself can call it",
             "HOST=0.0.0.0", "set in the Dockerfile; laptop keeps 127.0.0.1"),
            ("SIGTERM ignored (process 1)", "docker stop waits 10 s, then SIGKILL",
             "a SIGTERM handler", "raise KeyboardInterrupt: same path as Ctrl+C"),
            ("COPY . . copies everything", "database, logs, tests in the image",
             ".dockerignore", "plus a non-root user and a health check")]
    for i, (p1, p2, f1, f2) in enumerate(rows):
        y = 80 + i * 70
        s.box(60, y, 340, 54, p1, p2, color="red")
        s.box(480, y, 340, 54, f1, f2, color="green")
        s.arrow(402, y + 27, 478, y + 27)
    s.note("Each fix is a setting or a signal, not a rewrite. The app itself barely changed.")
    s.save(OUT + "p3-container-fixes.svg")


def ci_gate():
    s = Svg(880, 330, "Every push goes through the same gate")
    s.box(30, 110, 130, 50, "git push", "or a pull request", color="grey")
    names = [("tests", "31: unit + real server"), ("security", "bandit scan"), ("image", "docker build")]
    for i, (n, sub) in enumerate(names):
        s.box(210 + i * 170, 110, 150, 50, n, sub, color="blue")
        s.arrow(162 + i * 170 if i == 0 else 192 + i * 170 - 30, 135, 208 + i * 170, 135)
    s.box(720, 70, 140, 46, "merge allowed", color="green")
    s.box(720, 160, 140, 46, "merge blocked", "you get an email", color="red")
    s.arrow(702, 128, 718, 98, "all pass", dx=-30, dy=-6)
    s.arrow(702, 142, 718, 178, "any fails", dx=-30, dy=18)
    s.rect(210, 220, 490, 44, "yellow", rx=8, dash=True)
    s.text(455, 247, "ci_local.py: the same steps on your laptop, before you push", size=12)
    s.note("No step depends on anyone remembering. A red check blocks the merge.")
    s.save(OUT + "p3-ci-gate.svg")


PART4 = [access_checks, real_server_test, container_fixes, ci_gate]
for build in PART4:
    build()


# ---------- Part 5: The database as the last line of defense (50-52) ----------

def schema_rules():
    s = Svg(880, 320, "Rules in the code only vs rules in the tables")
    s.box(40, 80, 170, 50, "the app", "checks in Python", color="blue")
    s.box(40, 170, 170, 50, "a clean-up script", "skips the Python", color="red")
    s.box(330, 115, 200, 70, "pagebound.db", "the last line of defense", color="purple")
    s.arrow(212, 105, 328, 140)
    s.arrow(212, 195, 328, 160)
    rules = [("REFERENCES books(id)", "no orphan loans"), ("NOT NULL", "no loan without a member"),
             ("CHECK (available BETWEEN 0 AND copies)", "no -1, no 7 of 5"), ("UNIQUE (name)", "no two sams")]
    for i, (r, why) in enumerate(rules):
        y = 62 + i * 50
        s.rect(580, y, 270, 40, "green", rx=6, width=1.2)
        s.text(715, y + 17, r, size=11, bold=True)
        s.text(715, y + 32, why, size=10.5, color=MUTED)
    s.arrow(532, 150, 578, 150)
    s.text(440, 262, "SQLite: PRAGMA foreign_keys = ON, on every connection, or REFERENCES does nothing",
           size=12, color="#C94343")
    s.note("Bad data from any source is refused: 5 of 5 bad changes, each with a clear error.")
    s.save(OUT + "p3-schema-rules.svg")


def index_scan():
    s = Svg(880, 330, "Finding Alex's loans: read everything, or jump straight there")
    s.text(220, 62, "SCAN loans", bold=True)
    for r in range(6):
        for c in range(12):
            s.rect(40 + c * 30, 76 + r * 22, 24, 16, "red" if (r, c) != (3, 7) else "green", rx=2, width=1)
    s.text(220, 230, "reads all 300,000 rows: 13.6 ms", size=12)
    s.text(220, 250, "3,000,000 rows: 132 ms (10x data, 10x time)", size=11.5, color=MUTED)
    s.text(650, 62, "SEARCH USING INDEX loans_by_member", bold=True)
    s.box(590, 78, 120, 34, "a ... z", color="blue", size=11)
    s.box(510, 140, 110, 34, "a ... m", color="blue", size=11)
    s.box(670, 140, 110, 34, "n ... z", color="grey", size=11)
    s.box(500, 196, 130, 30, "alex: loan 1", color="green", size=11)
    s.arrow(650, 114, 565, 138)
    s.arrow(650, 114, 725, 138, color="grey")
    s.arrow(565, 176, 565, 194)
    s.text(650, 250, "a few steps at any size: 0.3-0.6 ms", size=12)
    s.note("Price: each insert also updates the index. Loading 300,000 loans: 0.7 s became 3.6 s.")
    s.save(OUT + "p3-index-scan.svg")


def atomic_borrow():
    s = Svg(880, 290, "Two servers, one book: read-then-write vs one atomic step")
    s.text(220, 60, "Before: each server has its own lock", bold=True)
    s.box(40, 76, 160, 44, "server 1", "reads: 3 left", color="blue")
    s.box(240, 76, 160, 44, "server 2", "reads: 3 left", color="blue")
    s.box(40, 150, 160, 44, "writes 2", "+ a loan", color="red")
    s.box(240, 150, 160, 44, "writes 2", "+ a loan", color="red")
    s.arrow(120, 122, 120, 148)
    s.arrow(320, 122, 320, 148)
    s.text(220, 226, "two loans, one copy taken: 6 loans for 3 copies", size=11.5, color="#C94343")
    s.text(650, 60, "After: the database decides", bold=True)
    s.rect(480, 76, 360, 118, "green", rx=8)
    s.text(660, 102, "UPDATE books SET available = available - 1", size=11.5, bold=True)
    s.text(660, 122, "WHERE id = ? AND available > 0", size=11.5, bold=True)
    s.text(660, 148, "rowcount 1: you got a copy, now add the loan", size=11)
    s.text(660, 168, "rowcount 0: none left", size=11)
    s.text(660, 226, "same transaction: copy and loan saved together", size=11.5, color=MUTED)
    s.note("A threading.Lock protects one process. The database protects every process.")
    s.save(OUT + "p3-atomic-borrow.svg")


PART5 = [schema_rules, index_scan, atomic_borrow]
for build in PART5:
    build()


# ---------- Note 53: the whole season ----------

def season_results():
    s = Svg(880, 590, "Pagebound, Season 1: one incident per note, one number per fix")
    rows = [("v0.1", "35", "fines", "0.30000000000000004", "exact cents"),
            ("", "36", "/health 404", "2 servers, 1 port", "port refused"),
            ("", "37", "race", "loans > copies", "3 of 3"),
            ("", "38", "memory leak", "40 MB", "0.2 MB"),
            ("v0.2", "39", "password reset", "50 tickets a week", "self-service"),
            ("", "40", "code review", "4 of 3 copies", "caught in review"),
            ("", "41", "refactor", "8 of 11 same", "11 of 11"),
            ("v0.3", "42", "mail server down", "4.5 s, loan undone", "0.27 s"),
            ("", "43", "audiobook", "crash", "21 days, no old code"),
            ("", "44", "search page", "118,936 bytes", "1,400 bytes"),
            ("v0.4", "45", "SQL injection", "admin, no password", "401"),
            ("", "46", "My loans", "anyone could see", "401 / 403"),
            ("", "47", "log out", "501, token alive", "200, token dead"),
            ("", "48", "container", "nobody answers", "HOST, SIGTERM"),
            ("", "49", "broken main", "2 days unnoticed", "blocked on push"),
            ("v0.5", "50", "clean-up script", "5 of 5 accepted", "5 of 5 refused"),
            ("", "51", "slow pages", "13.6 ms", "0.5 ms"),
            ("", "52", "two servers", "6 loans, 3 copies", "3 loans"),
            ("v1.0", "53", "release check", "", "PASS")]
    s.text(150, 60, "note", bold=True, size=11)
    s.text(260, 60, "incident", bold=True, size=11)
    s.text(470, 60, "before", bold=True, size=11)
    s.text(720, 60, "after", bold=True, size=11)
    for i, (tag, note, what, before, after) in enumerate(rows):
        y = 72 + i * 24
        if tag:
            s.text(70, y + 15, tag, bold=True, size=11, color="#7452B8")
        s.text(150, y + 15, note, size=11)
        s.text(260, y + 15, what, size=11)
        if before:
            s.rect(370, y + 2, 200, 19, "red", rx=4, width=1)
            s.text(470, y + 15, before, size=10.5)
        s.rect(620, y + 2, 200, 19, "green", rx=4, width=1)
        s.text(720, y + 15, after, size=10.5)
    s.note("Note 48's container outputs are waiting for the Docker base image; everything else was run.")
    s.save(OUT + "p3-season-results.svg")


season_results()
