---
title: Continuous Integration and Delivery
tags: [phase-3, devops]
aliases: [CI/CD, CI, CD, GitHub Actions, Feature Flags, Trunk-Based Development]
---

# Continuous Integration and Delivery

← [[48 Docker]] · [[Phase 3 - Start Here|Home]] · **Next:** [[50 Database Design]] → · [[Software Engineering Roadmap#Continuous Integration and Delivery|Roadmap card]]

> [!abstract] After this note, you can
> Build an automatic pipeline that checks each change and ships it safely, so that deploying becomes boring. You'll also give [[Pagebound - The Running Story|Pagebound]] a pipeline that would have stopped this week's broken push, and ship release **v0.4**.

> [!bug] Incident Card · Pagebound
> **Friday, 11:00.** You pull the latest code and run the tests: two fail. `git log` shows a teammate's commit from Wednesday, *"Rename user_for to current_user, reads better"*. They clicked around the app, it worked, and they pushed. Nobody ran the tests for two days, and three other people built on top of the broken code.
>
> **Your job:** fix it, then make sure no broken push can go unnoticed again, without relying on anyone's memory.

## Lab 1 - Break It

*About 5 minutes.* The teammate renamed a method in `auth.py`:

```python
    def current_user(self, header):   # was: user_for
```

and updated the one call in `server.py`. The app works: log in, open "My loans", all fine. Now run what nobody ran:

```bash
python -m pytest -q
```

```text
>       assert sessions.user_for(f"Bearer {token}") == {"name": "sam"}
E       AttributeError: 'Sessions' object has no attribute 'user_for'

test_auth.py:42: AttributeError
...
FAILED test_auth.py::test_a_token_means_a_user_and_a_made_up_one_means_nobody
FAILED test_auth.py::test_logging_out_ends_the_session - AttributeError: 'Ses...
2 failed, 29 passed in 3.26s
```

The tests still call the old name. The fix takes seconds: use `current_user` in `test_auth.py`. The real problem is that it took **two days** to notice.

> [!bug] A check that depends on memory isn't a check
> Everyone *meant* to run the tests. On a busy day, somebody won't. Tests only protect you when they run on every change, automatically, and a failure blocks the merge. That's continuous integration.


## The Big Idea

Imagine a team that merges all its work once every three months. Everything conflicts, and testing takes weeks. Release day is terrifying.

Now imagine that every small change is automatically tested within minutes, and it can go live the same day. Each release is tiny, so it's easy to check and easy to undo. **Frequent, small and automated is the safest way to ship.** [DORA's research](https://dora.dev/) backs this up.

![[ci-pipeline.svg]]

## The Three Terms

![[delivery-vs-deployment.svg]]

| Term | Meaning | Question it answers |
|---|---|---|
| **Continuous integration (CI)** | Everyone merges often, and each merge is automatically built and tested | Does it still work? |
| **Continuous delivery** | Every passing change is ready to release, at the press of a button | Could we ship right now? |
| **Continuous deployment** | Every passing change goes live automatically | Is it shipped yet? |

## Trunk-Based Development

CI only works if people really do merge often. **Trunk-based development** means short-lived branches that merge into `main` within a day or two.

```mermaid
gitGraph
    commit id: "A"
    branch small-fix
    commit id: "fix"
    checkout main
    merge small-fix
    commit id: "B"
    branch small-feature
    commit id: "part 1"
    checkout main
    merge small-feature
    commit id: "C"
```

| | Long-lived branches | Trunk-based |
|---|---|---|
| **Branch lifetime** | Weeks | Hours or a day or two |
| **Merge conflicts** | Painful | Small |
| **Unfinished work** | Hidden on a branch | Merged, but behind a [[#Feature Flags\|feature flag]] |

## Your First Pipeline - GitHub Actions

A pipeline is a file in your repo. Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Get the code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: pip

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Check style
        run: ruff check .

      - name: Run tests
        run: python -m pytest
```

Push it to GitHub, and open the **Actions** tab. Each push and pull request now runs your checks automatically. See the [GitHub Actions docs](https://docs.github.com/en/actions).

| Word | Meaning |
|---|---|
| **Workflow** | The whole automated process |
| **Trigger** (`on`) | What starts it |
| **Job** | A group of steps on one machine |
| **Step** | One command or action |
| **Runner** | The machine that does the work |

> [!tip] Turn on branch protection
> In your GitHub settings, require the CI check to pass before merging. Otherwise, it's only a suggestion.

### Lab 2 - Fix It

![[p3-ci-gate.svg]]

*About 20 minutes.* First fix the tests (`user_for` → `current_user`, four places in `test_auth.py`). Then add Pagebound's pipeline. It runs the unit **and** integration tests from [[47 Integration Testing]], the security scan promised in [[45 Security Fundamentals]], and builds the Docker image from [[48 Docker]], but only if the checks passed:

> [!example]- .github/workflows/ci.yml (new)
> %% embed _tools/p3_labs/49/ci.yml %%
> ```yaml
> # Save as .github/workflows/ci.yml. GitHub runs it on every push to main and every pull request.
> name: CI
>
> on:
>   push:
>     branches: [main]
>   pull_request:
>
> permissions:
>   contents: read                 # the pipeline may read the code, nothing more
>
> jobs:
>   check:
>     runs-on: ubuntu-latest
>     timeout-minutes: 10
>     steps:
>       - uses: actions/checkout@v4
>
>       - uses: actions/setup-python@v5
>         with:
>           python-version: "3.13"     # the same Python as the Docker image
>
>       - name: Install the tools
>         run: python -m pip install pytest bandit
>
>       - name: Tests (unit and integration)
>         run: python -m pytest -q
>
>       - name: Security scan
>         run: python -m bandit -q -ll store.py server.py auth.py loans.py notifiers.py policies.py audiobooks.py stats.py
>
>   image:
>     needs: check                     # only build an image from code that passed
>     runs-on: ubuntu-latest
>     steps:
>       - uses: actions/checkout@v4
>       - name: Build the Docker image
>         run: docker build -t pagebound:${{ github.sha }} .
> ```

Notice `python-version: "3.13"`. The pipeline tests on the same Python as the Docker image, not whatever is on your laptop.

GitHub runs this file, so you can't run it on your own computer. But you can run the **same steps** before you push. `ci_local.py` does that, and says plainly which steps it skipped:

> [!example]- ci_local.py (new)
> %% embed _tools/p3_labs/49/ci_local.py %%
> ```python
> """Run the same checks as .github/workflows/ci.yml, on your laptop, before you push.
> Usage: python ci_local.py [--skip docker]
> """
> import importlib.util
> import shutil
> import subprocess
> import sys
>
> APP = ["store.py", "server.py", "auth.py", "loans.py", "notifiers.py", "policies.py",
>        "audiobooks.py", "stats.py"]
> STEPS = [
>     ("tests", [sys.executable, "-m", "pytest", "-q"]),
>     ("security", [sys.executable, "-m", "bandit", "-q", "-ll", *APP]),
>     ("docker", ["docker", "build", "-q", "-t", "pagebound:ci", "."]),
> ]
> skip = sys.argv[sys.argv.index("--skip") + 1:] if "--skip" in sys.argv else []
>
>
> def why_skip(name):
>     if name in skip:
>         return "skipped with --skip (GitHub still runs it)"
>     if name == "security" and importlib.util.find_spec("bandit") is None:
>         return "bandit isn't installed: python -m pip install bandit"
>     if name == "docker" and shutil.which("docker") is None:
>         return "Docker isn't installed (GitHub still runs it)"
>     return None
>
>
> failed, skipped = False, 0
> for name, command in STEPS:
>     reason = why_skip(name)
>     if reason:
>         print(f"SKIP  {name:<10} {reason}")
>         skipped += 1
>         continue
>     done = subprocess.run(command, capture_output=True, text=True)
>     lines = (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]
>     print(f"{'PASS' if done.returncode == 0 else 'FAIL'}  {name:<10} {lines[-1][:70]}")
>     failed = failed or done.returncode != 0
>
> note = f" ({skipped} skipped: GitHub runs every step)" if skipped else ""
> print("\nCI: FAIL, don't push this" if failed else f"\nCI: PASS{note}")
> sys.exit(1 if failed else 0)
> ```

On Wednesday's code, it would have said no:

```text
$ python ci_local.py --skip docker
FAIL  tests      2 failed, 29 passed in 3.31s
SKIP  security   bandit isn't installed: python -m pip install bandit
SKIP  docker     skipped with --skip (GitHub still runs it)

CI: FAIL, don't push this
```

After the fix:

```text
$ python ci_local.py --skip docker
PASS  tests      31 passed in 3.19s
SKIP  security   bandit isn't installed: python -m pip install bandit
SKIP  docker     skipped with --skip (GitHub still runs it)

CI: PASS (2 skipped: GitHub runs every step)
```

Install bandit to run the scan too. Drop `--skip docker` when Docker is running.

> [!warning] What was not run for these notes
> The GitHub side, pushing and watching the workflow run, wasn't run here, because it needs your GitHub account. The `security` and `docker` steps were skipped in the output above. Push to your own repo, open the **Actions** tab, and you'll see the same steps. Then turn on branch protection (tip above), so a red check blocks the merge.

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 49 - Main was broken for two days
> - **What broke:** a rename in auth.py broke 2 tests; nobody ran them for two days.
> - **Why:** running tests depended on people remembering.
> - **Fix:** updated the tests. Added .github/workflows/ci.yml: tests, bandit and a Docker build
>   on every push and pull request. ci_local.py runs the same steps before you push.
> ```

### Boss Check: Release v0.4

Part 4 is done. Queries keep data apart from code (45), members only see their own loans and passwords are hashed (46), real-server tests catch wiring bugs (47), Pagebound runs in a container (48), and every push is checked (49). Prove it:

```bash
python ci_local.py
python owasp_check.py
python race_check.py
```

```text
PASS  tests      31 passed in 3.19s
...
1. Nobody logged in:             401  not_logged_in    ok
2. Sam, logged in:               403  not_yours        ok
3. Alex, about alex:             200  Emma             ok
...
BOSS CHECK: PASS
```

(Start the server first for the last two. With bandit and Docker, the other two steps should say PASS as well.) Tag it:

```bash
git add .
git commit -m "Secure logins, integration tests, Docker image and CI"
git tag v0.4
git push --tags
```

## A Complete Pipeline

```mermaid
flowchart LR
    A[Lint] --> B[Unit tests]
    B --> C[Integration tests]
    C --> D[Security scan]
    D --> E[Build image]
    E --> F[Deploy to staging]
    F --> G[Smoke test]
    G --> H[Deploy to production]
    H --> I[Watch metrics]
```

**Put the fastest checks first,** so that simple problems fail in seconds.

```yaml
name: Full pipeline

on:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17
        env:
          POSTGRES_PASSWORD: test-only-password
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready"
          --health-interval 5s
          --health-timeout 3s
          --health-retries 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install -r requirements.txt
      - run: ruff check .
      - run: python -m pytest tests/unit
      - run: python -m pytest tests/integration
        env:
          DATABASE_URL: postgresql://postgres:test-only-password@localhost:5432/postgres
      - run: pip install pip-audit && pip-audit

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t my-app:${{ github.sha }} .

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: production
    steps:
      - run: echo "Deploy my-app:${{ github.sha }} here"
```

Notice these points:

- `services` starts a real database for [[47 Integration Testing|integration tests]].
- `needs` makes the jobs run in order.
- The image is tagged with the **commit hash**, so you always know exactly what's running.
- `environment: production` can require a person's approval.

## Build Once, Deploy Everywhere

```mermaid
flowchart LR
    A[Commit] --> B[Build image abc123 once]
    B --> C[Staging runs abc123]
    C --> D[Production runs abc123]
```

**Don't rebuild for each environment.** Otherwise, what you tested isn't what you ship. Build one **artifact**, and change only the configuration, using environment variables.

## Secrets in Pipelines

Pipelines often need passwords and keys to deploy. Those must never be in the workflow file.

```yaml
name: Deploy

on: workflow_dispatch

permissions:
  contents: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Deploy
        run: ./deploy.sh
        env:
          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
```

Add secrets under **Settings → Secrets and variables → Actions**. GitHub hides them in logs, but you should still never print them.

## Hardening the Pipeline

A pipeline can reach production, so it's a prime target for attackers. See [[46 OWASP Top 10#A03 Software Supply Chain Failures]].

| Risk | Defense |
|---|---|
| Too much access | Set `permissions:` to the minimum |
| A hijacked third-party action | Pin actions to a full commit hash |
| Pull requests from strangers reading secrets | GitHub withholds secrets from fork pull requests by default. Don't weaken it |
| Long-lived cloud keys | Use short-lived credentials with [OIDC](https://docs.github.com/en/actions/concepts/security/openid-connect) |
| Vulnerable dependencies | Scan in CI, and use Dependabot |

## Feature Flags

![[feature-flag.svg]]

A **feature flag** separates **deploying** code from **releasing** a feature. This has big benefits:

- Merge unfinished work safely, since it's switched off
- Try a feature on 1% of users first
- If something breaks, switch it off in seconds, with no deploy

```python
import hashlib

FLAGS = {"new_checkout": 10}   # Percent of users who get it

def is_enabled(flag, user_id):
    percent = FLAGS.get(flag, 0)
    digest = hashlib.sha256(f"{flag}:{user_id}".encode()).hexdigest()
    bucket = int(digest, 16) % 100
    return bucket < percent

enabled = sum(is_enabled("new_checkout", user) for user in range(10000))
print(f"About 10%: {900 < enabled < 1100}")

print(is_enabled("new_checkout", 7) == is_enabled("new_checkout", 7))
print(is_enabled("unknown_flag", 7))
```

Output:

```text
About 10%: True
True
False
```

Hashing keeps each user in the same group on every visit. Unknown flags default to off, which fails safely.

> [!warning] Remove old flags
> Each flag doubles the paths through your code. Once a feature is fully live, delete its flag.

## Safe Deployments

| Strategy | How it works | Picture |
|---|---|---|
| **Rolling** | Replace servers a few at a time | Old old old → new old old → new new new |
| **Blue-green** | Run two copies, then switch traffic | Blue live, green ready, then flip |
| **Canary** | Send a little traffic to the new version | 1% → 10% → 100%, watching errors |

More is on the [[Software Engineering Roadmap#Deployment Strategies|Deployment Strategies card]].

### Rolling Back

Know how to undo a release **before** you need to. Usually, you redeploy the previous image.

```bash
kubectl rollout undo deployment/my-app
```

Or, in a simple setup:

```bash
docker compose pull && IMAGE_TAG=abc123 docker compose up -d
```

> [!important] Database changes can't simply be undone
> Code rolls back easily, but data doesn't. Make schema changes backward compatible, using [[50 Database Design#Safe Schema Changes|expand and contract]].

## A Peek at GitOps

**GitOps** means Git holds the desired state of your production system. A tool like Argo CD watches the repo, and makes production match. To deploy or roll back, you just change a file and merge. Every change is then reviewed and recorded.

## What Makes a Good Pipeline?

| Quality | Target |
|---|---|
| **Fast** | Under 10 minutes for the main checks |
| **Reliable** | No [[47 Integration Testing#Flaky Tests\|flaky tests]] |
| **Trusted** | A green build means safe to ship |
| **Repeatable** | You can run the same steps locally |

> [!tip] Keep the logic in scripts
> Put real commands in a script or `Makefile`, and have CI call that. Then you can run and debug the same steps on your own machine.

```bash
make test
```

## Common Mistakes

> [!warning] Watch out for these
> - Letting the main branch stay broken. Fixing it comes first
> - Slow pipelines that people stop waiting for
> - Secrets in workflow files
> - Rebuilding separately for each environment
> - Giving pipelines full access to everything
> - Long-lived branches, which defeat the whole idea

## Practice

**1. Which term?**
- Every merge is tested automatically, but releases happen monthly
- Each passing change goes live with no human step
- Everything's always ready, and a person clicks release

> [!example]- Answer to question 1
> Continuous integration, continuous deployment, continuous delivery.

**2. Order these.** Build image, deploy to production, unit tests, lint, smoke test on staging.

> [!example]- Answer to question 2
> Lint, unit tests, build image, smoke test on staging, deploy to production. The fastest checks go first.

**3. Spot the problems.**

```yaml
name: Bad

on: push

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - run: ./deploy.sh --token sk_live_abc123
```

> [!example]- Answer to question 3
> A real secret is in the file, so anyone who can read the repo has it. It deploys on **every** push from any branch, with no tests at all. And it has no `permissions` block.

**4. Why flags?** Your new checkout is half finished, but your team merges daily. What do you do?

> [!example]- Answer to question 4
> Merge it behind a feature flag that's switched off. It goes to production, but no user sees it until it's ready.

**5. Roadmap exercise.** Add a pipeline to your [[34 Phase 2 Final Project|library API]] that runs lint, tests, a security scan and an image build on each change. Aim to deploy on any day with confidence.

## Can You Do This?

- [ ] Explain CI, continuous delivery and continuous deployment
- [ ] Explain trunk-based development
- [ ] Write a GitHub Actions workflow
- [ ] Add a pipeline to Pagebound that blocks a broken push, and run its steps locally first
- [ ] Use a real database in CI
- [ ] Store and use secrets safely
- [ ] Build once, and promote one artifact
- [ ] Add a feature flag
- [ ] Explain rolling, blue-green and canary releases
- [ ] Roll back quickly

## Summary

> [!success] Remember
> - **Small and frequent beats big and rare.**
> - **Automate everything**, and put the fastest checks first.
> - **Build once. Deploy the same thing everywhere.**
> - **Feature flags** separate deploying from releasing.
> - Know your **rollback** before you need it.

**Next:** [[50 Database Design]] →
