---
title: Operating Systems
tags: [phase-3, systems]
aliases: [OS, Kernel, Processes, Threads, Virtual Memory, System Calls]
---

# Operating Systems

← [[35 Computer Organization and Architecture]] · [[Phase 3 - Start Here|Home]] · **Next:** [[37 Concurrency and Parallelism]] → · [[Software Engineering Roadmap#Operating Systems|Roadmap card]]

> [!abstract] After this note, you can
> Explain what the OS does for your program, how processes and threads differ, how virtual memory works, and work out why a system is slow. You'll also track down a "ghost" copy of [[Pagebound - The Running Story|Pagebound]] using the operating system's own tools.

> [!bug] Incident Card · Pagebound
> **Wednesday, 14:00.** The mobile team asked for a `/health` page, so their app can check that Pagebound is up. You add it, restart the server, and try it.
>
> `404 not found`. You check the code: the new lines are right there. You restart again. Still 404. *"Is Python ignoring my file?"*
>
> **Your job:** find out who is really answering on port 8000.

## Lab 1 - Break It

*About 10 minutes.* This lab behaves differently on Windows and on Linux or macOS. Both are worth seeing.

**1.** In a terminal, start Pagebound as usual, and leave it running:

```bash
python server.py
```

**2.** Now add the health page. In `server.py`, inside `do_GET`, add these two lines just above the `/books/` branch:

```python
        elif url.path == "/health":
            self.reply(200, {"status": "ok"})
```

**3.** Open a **second** terminal, and start the server again, as if you'd forgotten the first one:

```bash
python server.py
```

```text
Pagebound is running at http://127.0.0.1:8000  (Ctrl+C to stop)
```

**4.** In a third terminal, try the new page:

```bash
python tryit.py GET health
```

```text
404 {"error": "not found"}
```

> [!bug] You just reproduced the bug
> On **Windows**, both servers started without a complaint, and the **old** one, without your new code, keeps answering. On **Linux and macOS**, the second start fails instead with `OSError: [Errno 98] Address already in use` (or `[Errno 48]` on macOS). That's better, but it's easy to miss if you didn't read the output.
>
> Either way, the question is the same: which program owns port 8000? The **operating system** knows. Leave everything running.

![[p3-two-servers.svg]]

## The Big Idea

Many programs share one computer. Who decides which one runs next? Who stops one program reading another's memory? That's the **operating system (OS)**. Think of it as the manager of a shared building: it hands out rooms, keeps people out of each other's offices, and runs the shared services.

The core part of the OS is called the **kernel**.

## Kernel and User Space

![[kernel-user.svg]]

Your program runs in **user space**, where it has limited powers. It can't touch the disk or network directly. To do so, it asks the kernel through a **system call**, or **syscall**.

Think of a bank. You can't walk into the vault yourself. You ask the teller, who checks your details and goes for you.

```python
import os

os.write(1, b"Hello directly from a system call\n")
print(os.getpid() > 0)
```

Output:

```text
Hello directly from a system call
True
```

`print` calls `write` underneath. `1` means "standard output".

| System call | What it asks for |
|---|---|
| `open`, `read`, `write`, `close` | Work with files and devices |
| `fork`, `exec`, `exit` | Create and end processes |
| `mmap` | Get memory |
| `socket`, `connect`, `send` | Use the network |

> [!tip] See them live
> On Linux, run `strace -c ls` to see a program's system calls. Each one crosses into the kernel, so it costs far more than a normal function call. That's why buffered I/O exists.

**Other jobs the kernel does:**

- **Interrupts:** hardware taps the CPU on the shoulder. "A key was pressed." "A network packet has arrived." The CPU pauses, and the kernel handles it. That's much better than checking constantly.
- **Device drivers:** code that knows how to talk to each kind of hardware.
- **Permissions:** checks that you may do what you're asking. See [[08 Linux Basics#Permissions - Who Can Do What]].

## Processes

A **process** is a running program, with its own memory. The program is the recipe. The process is the cooking.

```mermaid
stateDiagram-v2
    [*] --> Ready: created
    Ready --> Running: gets a turn on the CPU
    Running --> Ready: turn is over
    Running --> Waiting: needs disk or network
    Waiting --> Ready: data has arrived
    Running --> [*]: exit
```

### Creating Processes

On Linux, one process makes another in two steps:

1. **fork:** make a copy of myself.
2. **exec:** replace that copy with a different program.

This is exactly what your shell does whenever you type a command.

```mermaid
sequenceDiagram
    participant S as Shell
    participant C as Child copy
    participant L as ls
    S->>C: fork
    C->>L: exec ls
    Note over S: Shell waits
    L->>S: exit, with a status code
    Note over S: Shell shows the next prompt
```

Python wraps all of this up in `subprocess`:

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-c", "print('hello from a child process')"],
    capture_output=True,
    text=True,
)
print(result.stdout.strip())
print("exit code:", result.returncode)
```

Output:

```text
hello from a child process
exit code: 0
```

An **exit code** of 0 means success. Anything else means failure.

### Talking Between Processes

Processes can't see each other's memory, so they need **inter-process communication (IPC)**.

| Method | Like | Example |
|---|---|---|
| **Pipe** | A tube from one to another | `sort file \| uniq` |
| **Socket** | A phone line, even across a network | Web servers |
| **Shared memory** | A shared whiteboard | Very fast, but needs care |
| **Signals** | A tap on the shoulder | Ctrl + C |
| **Files** | Leaving a note | Simple batch jobs |

```python
import subprocess
import sys

child = subprocess.run(
    [sys.executable, "-c", "import sys; print(sys.stdin.read().upper())"],
    input="sent through a pipe",
    capture_output=True,
    text=True,
)
print(child.stdout.strip())
```

Output:

```text
SENT THROUGH A PIPE
```

**Signals** are simple messages sent by the kernel:

| Signal | Sent by | Default effect |
|---|---|---|
| `SIGINT` | Ctrl + C | Stop |
| `SIGTERM` | `kill 1234` | Please stop cleanly |
| `SIGKILL` | `kill -9 1234` | Stop now. It can't be ignored |

> [!tip] A real production rule
> When a server gets `SIGTERM`, it should finish its current requests and then exit. This is called a **graceful shutdown**. Using `kill -9` first can lose work.

### Lab 2 - Fix It

*About 15 minutes.* Each running program is a **process** with a number, its **PID** (process ID). The OS also knows which process is listening on which **port**. Ask it.

**Step 1: find who owns the port.** On Windows:

```bash
netstat -ano | findstr :8000
```

```text
  TCP    127.0.0.1:8000         0.0.0.0:0              LISTENING       35080
  TCP    127.0.0.1:8000         0.0.0.0:0              LISTENING       45648
```

Two processes are listening on the same port. Your PIDs will differ. To see which one is older, run this in PowerShell:

```powershell
Get-Process -Id 35080,45648 | Select-Object Id, ProcessName, StartTime
```

```text
   Id ProcessName StartTime
   -- ----------- ---------
35080 python      12/6/2026 2:33:07 PM
45648 python      12/6/2026 2:33:08 PM
```

On Linux or macOS, `lsof -i :8000` shows the PID and the command in one go.

**Step 2: stop them, by PID.** Stop exactly the processes you found, never "every Python on the machine", which would kill other people's work too:

```bash
taskkill /PID 35080 /F
taskkill /PID 45648 /F
```

On Linux or macOS: `kill 35080`. This sends the process a **signal** called SIGTERM, a polite "please stop". `kill -9` (SIGKILL) is the impolite version: the process can't refuse, and can't clean up.

**Step 3: make the next accident loud.** Change the end of `server.py` so that the server:

- refuses to share a port on Windows, and says so clearly
- prints its own PID, so you know which process to stop
- reads the port from an **environment variable**, `PORT`, so you can run a second copy on purpose
- stops cleanly on `Ctrl+C`, giving the port back to the OS

> [!example]- server.py, with the health page and a safe start (complete file)
> %% embed _tools/p3_labs/36/server.py %%
> ```python
> import json
> import os
> import sys
> from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
> from urllib.parse import parse_qs, urlparse
>
> from store import Store
>
> store = Store()
>
>
> class Handler(BaseHTTPRequestHandler):
>     def reply(self, status, body):
>         data = json.dumps(body).encode()
>         self.send_response(status)
>         self.send_header("Content-Type", "application/json")
>         self.send_header("Content-Length", str(len(data)))
>         self.end_headers()
>         self.wfile.write(data)
>
>     def do_GET(self):
>         url = urlparse(self.path)
>         if url.path == "/search":
>             text = parse_qs(url.query).get("q", [""])[0]
>             self.reply(200, store.search(text))
>         elif url.path == "/health":
>             self.reply(200, {"status": "ok"})
>         elif url.path.startswith("/books/"):
>             book = store.get_book(int(url.path.split("/")[-1]))
>             self.reply(200 if book else 404, book or {"error": "not found"})
>         else:
>             self.reply(404, {"error": "not found"})
>
>     def do_POST(self):
>         size = int(self.headers.get("Content-Length", 0))
>         data = json.loads(self.rfile.read(size) or b"{}")
>         if self.path == "/borrow":
>             result = store.borrow(data["book_id"], data["member"])
>             status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result]
>             self.reply(status, {"result": result})
>         elif self.path == "/login":
>             user = store.login(data.get("name", ""), data.get("password", ""))
>             self.reply(200 if user else 401, user or {"error": "wrong name or password"})
>         else:
>             self.reply(404, {"error": "not found"})
>
>     def log_message(self, *args):
>         pass  # Keep the terminal quiet
>
>
> class Server(ThreadingHTTPServer):
>     allow_reuse_address = os.name != "nt"  # Windows: never share a port with another copy
>
>
> if __name__ == "__main__":
>     port = int(os.environ.get("PORT", "8000"))  # The environment decides, not the code
>     store.reset_demo()
>     try:
>         server = Server(("127.0.0.1", port), Handler)
>     except OSError as error:
>         sys.exit(f"Port {port} is busy. Is another Pagebound still running? ({error})")
>     print(f"Pagebound is running at http://127.0.0.1:{port}  (process {os.getpid()}, Ctrl+C to stop)")
>     try:
>         server.serve_forever()
>     except KeyboardInterrupt:
>         pass
>     finally:
>         server.server_close()  # Give the port back to the operating system
>         print("Pagebound stopped cleanly.")
> ```

Start it twice again:

```bash
python server.py
```

```text
Pagebound is running at http://127.0.0.1:8000  (process 51168, Ctrl+C to stop)
```

```bash
python server.py
```

```text
Port 8000 is busy. Is another Pagebound still running? ([WinError 10048] Only one usage of each socket address (protocol/network address/port) is normally permitted)
```

```bash
python tryit.py GET health
```

```text
200 {"status": "ok"}
```

Press `Ctrl+C` in the server's terminal, and it says `Pagebound stopped cleanly.` Want a second copy on purpose? Give it another port: `PORT=8001 python server.py` in Git Bash, or `$env:PORT=8001; python server.py` in PowerShell.

> [!success] Fixed, and proven
> One process owns the port, the new page answers, and the next time two copies collide, the second one refuses with a clear message. Commit, and add to `LOG.md`:
>
> ```markdown
> ## 36 - The new /health page said 404
> - **What broke:** an old server process kept answering on port 8000.
> - **Why:** two processes listened on one port (Windows allows it); the old code won.
> - **Fix:** found it with netstat, stopped it by PID; server refuses a busy port,
>   prints its PID, reads PORT from the environment, stops cleanly on Ctrl+C.
> ```

> [!info] Why `allow_reuse_address` differs by OS
> On Linux, "reuse address" lets a restarted server take its port back at once, instead of waiting about a minute after a crash. That's useful. On Windows the same setting lets a **second** program share a port that's still in use, which is what bit us. So the code turns it off only on Windows (`os.name == "nt"`).

## Threads

A **thread** is a path of execution inside a process. One process can have many threads, and they all share its memory.

![[process-vs-thread.svg]]

| | Process | Thread |
|---|---|---|
| **Memory** | Separate | Shared with its siblings |
| **Creating one** | Slower | Faster |
| **Talking** | Needs IPC | Just share variables |
| **If it crashes** | Others survive | Takes down the whole process |
| **Danger** | Low | [[37 Concurrency and Parallelism#Race Conditions\|Race conditions]] |

> [!example] Real examples
> - **Chrome** gives each site its own process, so a bad page can't easily reach or crash the others.
> - **A web server** may use many threads, to share one database connection pool.

**Green threads** are lightweight threads managed by your language, not the kernel. Go's goroutines are the famous example. You can run millions of them, because they're so cheap.

## The Scheduler

![[scheduler.svg]]

You might have hundreds of processes, but only a few CPU cores. The **scheduler** gives each one short turns, so fast that everything seems to run at once.

| Idea | Meaning |
|---|---|
| **Time slice** | How long one turn lasts, usually milliseconds |
| **Preemption** | The kernel can stop a process when its turn is up |
| **Priority** | Important work gets more turns |
| **Fairness** | Nobody should be left waiting forever |

Linux's scheduler, for example, tries to give each process a fair share of CPU time.

### Context Switches

Changing from one thread to another is called a **context switch**. The CPU saves one thread's registers, and loads the other's. It takes only microseconds, but the caches also go cold, so doing it too often wastes real time. That's one reason you can't simply use a million kernel threads.

## Virtual Memory

![[virtual-memory.svg]]

Each process believes it has a huge private memory, all to itself. That's an illusion managed by the kernel and CPU together, called **virtual memory**.

Memory is split into fixed-size blocks called **pages**, usually 4 KB. A **page table** maps each virtual page to a real place in RAM.

**This gives you four big benefits:**

| Benefit | How |
|---|---|
| **Isolation** | Process A simply has no way to name B's memory |
| **Simplicity** | Every program sees neat, continuous addresses |
| **More than RAM** | Rarely used pages can move to disk |
| **Sharing** | Two processes can map the same library once |

### Key Words

- **TLB:** a small cache of recent translations. Without it, every memory read would be much slower.
- **Page fault:** the page isn't in RAM. The kernel steps in, loads it, and the program continues without noticing.
- **Swapping:** moving pages to disk when RAM is full. Disk is thousands of times slower, so heavy swapping makes a machine crawl.
- **Copy-on-write:** after `fork`, parent and child share pages. A real copy happens only when one of them writes. That's why `fork` is fast.
- **OOM killer:** if memory really runs out, Linux's "out of memory" killer ends a process to save the system.

> [!example] A real production mystery
> Your container vanishes with exit code 137, and no error message. That's 128 + 9, meaning `SIGKILL`. If you didn't stop it yourself, the OOM killer probably ended it for going over its memory limit. To be sure, run `docker inspect NAME --format "{{.State.OOMKilled}}"`, or check `dmesg` and your memory graphs.

### Memory-Mapped Files

`mmap` makes a file look like memory. The kernel loads only the pages you touch, so you can work with files bigger than RAM.

```python
import mmap

with open("data.txt", "wb") as file:
    file.write(b"hello virtual memory")

with open("data.txt", "rb") as file:
    with mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as memory:
        print(memory[:5])
        print(memory.find(b"memory"))
```

Output:

```text
b'hello'
14
```

## Files and Storage

A **file system** organizes data on disk. It's covered on the [[Software Engineering Roadmap#File Systems|File Systems card]], but one thing matters now:

> [!warning] Writing isn't the same as saved
> `write` usually only reaches a kernel buffer in RAM. If the power fails, it's gone. To be sure, call `fsync`. This is why [[52 Transactions and ACID#The Write-Ahead Log|databases]] are so careful.

```python
import os

with open("important.txt", "w") as file:
    file.write("saved")
    file.flush()
    os.fsync(file.fileno())

print(open("important.txt").read())
```

Output:

```text
saved
```

## Containers Are Just Processes

A preview of [[48 Docker]]: a container isn't a small virtual computer. It's a normal process with two kernel features:

- **Namespaces:** limit what it can **see** (its own process list, network, files).
- **cgroups:** limit what it can **use** (CPU, memory).

## Why Is It Slow?

The roadmap's mastery test asks you to diagnose slowness. Almost all of it comes from one of four resources.

![[slow-diagnosis.svg]]

```mermaid
flowchart TD
    A[System is slow] --> B{Check with top}
    B -->|CPU near 100 percent| C[CPU problem: profile the code]
    B -->|CPU is low, wait is high| D[Disk problem: check with iostat]
    B -->|Memory full, swapping| E[Memory problem: check with free and vmstat]
    B -->|All look fine| F[Network problem or a slow dependency: check with ping and ss]
```

| Tool | Shows |
|---|---|
| `top`, `htop` | CPU and memory per process |
| `vmstat 1` | Run queue, memory and swap activity |
| `iostat -x 1` | Disk load and waiting |
| `ss -s`, `ping` | Connections and network delay |
| `strace -c`, `perf` | What a program spends its time on |

The tools are for Linux. On Windows, use **Task Manager** or **Resource Monitor**.

> [!tip] A useful method
> For each resource, check three things: **Utilization** (how busy?), **Saturation** (is work queuing?) and **Errors**. Brendan Gregg calls this the [USE Method](https://www.brendangregg.com/usemethod.html).

## Worked Project - Your Own Shell

A shell is a surprisingly small program: read a command, start a process, wait, repeat. This is the roadmap's exercise, and it makes the ideas real.

```python
import shlex
import subprocess

def run_command(line):
    parts = shlex.split(line)
    if not parts:
        return ""
    result = subprocess.run(parts, capture_output=True, text=True)
    return result.stdout

def shell():
    while True:
        line = input("mysh> ")
        if line in ("exit", "quit"):
            break
        try:
            print(run_command(line), end="")
        except FileNotFoundError:
            print(f"Command not found: {line}")

print(run_command("") == "")
```

Output:

```text
True
```

Call `shell()` to try it. Then add `cd`, which must be built in, because a child process can't change its parent's folder. After that, try pipes.

## Common Mistakes

> [!warning] Watch out for these
> - Using `kill -9` as your first choice
> - Thinking `write` means the data is safe on disk
> - Blaming the CPU without checking disk, memory and network
> - Sharing data between threads without any protection
> - Assuming more threads always means more speed

## Practice

**1. Which is it?** Process or thread?
- Isolate untrusted code
- Share a big in-memory cache
- Keep running if another part crashes

> [!example]- Answer to question 1
> Process, thread, process.

**2. Exit codes.** Your container's exit code is 137. What happened?

> [!example]- Answer to question 2
> 137 = 128 + 9, which is `SIGKILL`. If nobody stopped it, it was most likely killed by the OOM killer for going over its memory limit. `docker inspect` can confirm this.

**3. Diagnose.** A server is slow. CPU is 5% and memory is fine, but `iostat` shows the disk is 100% busy. What's the problem, and what might you check next?

> [!example]- Answer to question 3
> A disk bottleneck. Check for slow database queries with no index, or heavy logging. See [[51 Indexing]].

**4. Build.** Add `cd` and `exit` commands to the small shell above.

> [!example]- Answer to question 4
> ```python
> import os
> import shlex
> import subprocess
>
> def handle(line):
>     parts = shlex.split(line)
>     if parts and parts[0] == "cd":
>         os.chdir(parts[1])
>         return f"now in {os.path.basename(os.getcwd())}"
>     return subprocess.run(parts, capture_output=True, text=True).stdout
>
> os.makedirs("demo_folder", exist_ok=True)
> print(handle("cd demo_folder"))
> ```
>
> Output:
>
> ```text
> now in demo_folder
> ```

**5. Go deeper.** Read [OSTEP](https://pages.cs.wisc.edu/~remzi/OSTEP/), a free and friendly book, then try the labs in [MIT 6.1810](https://pdos.csail.mit.edu/6.828/).

## Can You Do This?

- [ ] Draw user space, kernel and hardware
- [ ] Explain what a system call is
- [ ] Find which process owns a port, and stop it by PID
- [ ] Explain fork and exec
- [ ] Compare processes and threads
- [ ] Explain what a context switch costs
- [ ] Explain pages, page faults and swapping
- [ ] Explain exit code 137
- [ ] Find whether slowness comes from CPU, memory, disk or network
- [ ] Build a small shell

## Summary

> [!success] Remember
> - The **kernel** manages everything. You ask it through **system calls**.
> - **Process:** separate memory. **Thread:** shared memory.
> - Every process has a **PID**. `netstat` or `lsof` tells you who owns a port; stop it by PID.
> - **Virtual memory** gives each process a private world.
> - Slowness almost always comes from **CPU, memory, disk or network**.

**Next:** [[37 Concurrency and Parallelism]] →
