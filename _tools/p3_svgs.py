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
