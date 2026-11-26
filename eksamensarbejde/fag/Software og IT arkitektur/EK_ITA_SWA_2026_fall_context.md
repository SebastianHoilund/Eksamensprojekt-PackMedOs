# Software Architecture — ITA Fall 2026 (Complete Course Context)

> **Source repository:** `EK_ITA_SWA_2026_fall` (EK Business Academy Copenhagen — 3rd Semester ITA, Fall 2026)  
> **Purpose:** Complete, self-contained reference and context file for the entire Software Architecture course. Contains the full lecture book content (root overview, curriculum, every session README, evaluation materials, and tutorials) together with structured, lossless summaries of every sub-repository, runnable example, script, and dataset included in the course.  
> **Language note:** Mirrors the original course repository — Sessions 1–10 are in English; Sessions 11–20 are in Danish (with English technical terminology).

---

## Table of Contents

- [Course Overview (`README.md`)](#course-overview-readmemd)
- [Curriculum (`curriculum.md`)](#curriculum-curriculummd)
- [Part I — IT-Infrastructure Foundations (Sessions 01–05)](#part-i--it-infrastructure-foundations-sessions-0105)
  - [Session 01: Introduction to 3rd Semester](#session-01-introduction-to-3rd-semester)
  - [Session 02: Terminal, Linux & Git](#session-02-terminal-linux--git)
  - [Session 03: The Command Line — Pipes & HTTP](#session-03-the-command-line--pipes--http)
  - [Session 04: Networking — How Services Talk](#session-04-networking--how-services-talk)
  - [Session 05: Docker, Compose & the Cloud](#session-05-docker-compose--the-cloud)
- [Part II — Software Architecture Foundations & Layered Architecture (Sessions 06–09)](#part-ii--software-architecture-foundations--layered-architecture-sessions-0609)
  - [Session 06: Intro to Software Architecture](#session-06-intro-to-software-architecture)
  - [Session 07: Quality Attributes](#session-07-quality-attributes)
  - [Session 08: Layered Architecture](#session-08-layered-architecture)
  - [Session 09: Layered Architecture (Hands-on)](#session-09-layered-architecture-hands-on)
- [Part III — REST APIs, Contracts, OpenAPI & Mid-Semester Project (Sessions 10–17)](#part-iii--rest-apis-contracts-openapi--mid-semester-project-sessions-1017)
  - [Session 10: REST API Architecture I — Constraints, Resources, Methods](#session-10-rest-api-architecture-i--constraints-resources-methods)
  - [Session 11: Når andre afhænger af dit API (REST API Architecture II)](#session-11-når-andre-afhænger-af-dit-api-rest-api-architecture-ii)
  - [Session 12: Skriv kontrakten ned · OpenAPI](#session-12-skriv-kontrakten-ned--openapi)
  - [Sessions 14–17: Project — Small Distributed System](#sessions-1417-project--small-distributed-system)
- [Part IV — Data Architecture & Semantic Search (Sessions 18–19)](#part-iv--data-architecture--semantic-search-sessions-1819)
  - [Session 18: Dataarkitektur · Søg på betydning med en vektordatabase](#session-18-dataarkitektur--søg-på-betydning-med-en-vektordatabase)
  - [Session 19: Dataarkitektur 2 · Semantisk søgning i jeres notes-service](#session-19-dataarkitektur-2--semantisk-søgning-i-jeres-notes-service)
- [Part V — Security Architecture & Exam Project (Sessions 20–29)](#part-v--security-architecture--exam-project-sessions-2029)
  - [Session 20: Sikkerhedsarkitektur · Hvor ligger jeres *secrets*?](#session-20-sikkerhedsarkitektur--hvor-ligger-jeres-secrets)
  - [Sessions 22–29: Exam Project](#sessions-2229-exam-project)
- [Appendix — Running Project Evolution & Architectural Quick Reference](#appendix--running-project-evolution--architectural-quick-reference)

---

## Course Overview (`README.md`)

**Software Architecture — ITA Fall 2026**  
**EK Business Academy Copenhagen**

A 29-session course on software architecture for ITA students. Each session is 3 hours.

### Course goals

- Recognise architectural decisions in real systems — not just diagrams.
- Make and defend your own architectural choices on small systems.
- Be able to read and critique a system specification, REST API, or codebase you've never seen before.

### Structure

- **1 intro session** (Session 1) — 3rd-semester welcome, semester overview, and toolkit setup (Mistral Vibe install).
- **4 IT-infrastructure foundations sessions** (2–5) — hands-on terminal/Linux/Git, bash/HTTP + M2M security, networking, and Docker/Compose + cloud; ends with a mandatory group assignment.
- **10 teaching sessions** (6–12, 18–20) covering architecture basics, quality attributes, layered architecture, REST APIs, API contracts & OpenAPI, data architecture (embeddings and vector search), and security architecture (secrets and tokens). Sessions 13 and 21 have no material yet.
- **4 mid-semester project sessions** (14–17) — small distributed system.
- **8 exam project sessions** (22–29) — each group finds a real customer, maps the company's architecture, then designs, implements, and defends an architecture of their own choosing, present at exam.

### Repository layout

Each session is its own folder, numbered. Teaching sessions have a `README.md` with goals, reading, and exercises; some also contain runnable `example-*` folders (`docker compose up`). Project/exam sessions hold a short stub until their briefs are written.

---

## Curriculum (`curriculum.md`)

**Curriculum — Software Architecture (ITA, Fall 2026)**  
**EK Business Academy Copenhagen** · 29 sessions × 3 hours

This course teaches software architecture as **decisions, boundaries, and conventions** — the rules a system commits to so it can grow without collapsing under its own weight. You'll **read real systems with an AI coding agent**, build and change small ones of your own, and learn to defend your choices.

> **Method in one line:** read *structure*, not syntax — then verify what the agent tells you against the code yourself.

### How a session works

- **IT-infrastructure foundations (Sessions 2–5)** — keyboard-first: setup, live teachings, and an in-class exercise you commit to Git.
- **Architecture reading (Sessions 6–10)** — *Before Class*, *Today's Teachings* anchored in a real codebase, an *Exercise*, and an *Investigation (after class)*: ask your agent, **verify against the code**, write it up.
- **Building on the notes-service (Sessions 9–12, 18–19)** — the small layered Node.js notes-service from Session 9 is the running project. Each session adds to it: a new persistence layer, an API other pairs depend on, an OpenAPI contract, semantic search. From Session 11 the material is in Danish and opens with *Dagens spørgsmål*, followed by demos and *Miniøvelser*.
- **Optional** readings are never required — hands-on first.

### What you need

- A laptop with **Docker Desktop** (introduced in Session 2, used throughout).
- An **LLM coding agent** (e.g. Claude Code, Mistral Vibe) — the course's core tool.
- **Git / GitHub**, and **Insomnia** as HTTP client (from Session 11).

#### The code you'll work with

| Code | Role | Where it's used |
|---|---|---|
| `mistral-vibe-ek-ita` | The **spine** — a small CLI agent, the first real codebase you read | Sessions 1–2, 6–8, 10 |
| `example-*` folders in the session folders | **Runnable** examples (`docker compose up`) | Sessions 8, 9, 12, 18, 19 |
| Your own **notes-service** | The system you build and change | Sessions 9, 11, 12, 19, 20 |

### Session overview

**Sessions 2–5** are the **IT-infrastructure foundations block**; architecture teaching runs **Sessions 6–12** and **18–20**, with the project block at **14–17**; the exam project is **Sessions 22–29**. Session 1 is a 3rd-semester intro session. Sessions 13 and 21 have no material yet.

| # | Topic | What you do |
|:-:|-------|-------------|
| 1 | **Introduction to 3rd semester** | Semester overview and toolkit setup after the shared welcome — install Mistral Vibe and watch a first agent investigation. |
| **2** | **Terminal, Linux & Git** | Run a Linux machine in a container, navigate the shell, file permissions, install software with `apt`, save and push work with Git. |
| **3** | **The command line — pipes & HTTP** | stdin/stdout/stderr, pipes and the text toolkit; `curl` and just enough HTTP; an authenticated request with a bearer token. |
| **4** | **Networking — how services talk** | Ports and listening processes, `localhost`/`0.0.0.0`, DNS, the client–server round-trip; why the network is unreliable. |
| **5** | **Docker, Compose & the cloud** | Images vs containers, write a `Dockerfile`, multi-service `docker compose`; on-prem vs cloud (IaaS/PaaS/SaaS). **Mandatory group assignment** issued. |
| 6 | **Intro to software architecture** | "Where is the architecture?" in `mistral-vibe-ek-ita`: decisions, boundaries, conventions. Ask the agent, then check. |
| 7 | **Quality attributes** | Performance, scalability, availability, security, maintainability, cost — the trade-offs, and quality-attribute *scenarios*. |
| 8 | **Layered architecture** | Layers and the downward dependency rule; is Vibe layered? Runnable notes service in Kotlin, Python and Node. |
| 9 | **Layered architecture (hands-on)** | Live demo of a minimal two-layer Node.js notes-service, then swap its persistence layer yourself — to a JSON API and to MongoDB in Docker. |
| 10 | **REST API I** | Probe GitHub's API hands-on: resources, methods, status codes, the REST constraints. |
| 11 | **Når andre afhænger af dit API** | Pairs use each other's notes-service without reading the code, then change it: the API contract, breaking vs non-breaking changes, versioning, useful error responses. |
| 12 | **Skriv kontrakten ned · OpenAPI** | Write the notes-service contract as an OpenAPI spec, serve it with Swagger UI, and check it against the real API. |
| **14–17** | **Project: small distributed system** | *No teaching.* Build a modular monolith, applying the architecture concepts from the course so far. |
| 18 | **Dataarkitektur · Søg på betydning** | Embeddings and vector databases: a side-by-side search engine (MySQL `LIKE` vs Qdrant), music in Spotify, and your own embeddings with Ollama. |
| 19 | **Dataarkitektur 2 · Semantisk søgning** | A full-day tutorial: add Ollama and Qdrant to your notes-service in the right layers. MongoDB is the source of truth; Qdrant is an index you can rebuild. |
| 20 | **Sikkerhedsarkitektur · Hvor ligger jeres *secrets*?** | Hunt down the secrets you've used all semester; authentication vs authorisation (`401` vs `403`), tokens with scopes and expiry; give your notes-service its own API key; what to do when a secret leaks — revoke first. |
| **22–29** | **Exam project** | *No teaching.* Each group finds a real project at a real customer, maps the company's architecture, then designs, implements, and defends an architecture of their own choosing. |

### Projects & exam

- **Foundations group assignment (issued S5, "Containerised Toolbox")** — a small runnable `docker compose` project (a group-written bash tool + `Dockerfile` + a 2-service compose file, on GitHub). Pass/needs-rework; ties together the infrastructure block.
- **Mid-semester project (14–17)** — a small distributed system, built as a **modular monolith**.
- **Exam project (22–29)** — the assessment. Each group finds a real project at a real customer, maps the company's architecture, then designs, implements, and defends an architecture of their own choosing, before presenting and defending it at the exam.

### How to read this course

- **Hands-on first.** Engage with the in-class activity before the optional readings.
- **Verify everything.** When the agent tells you how a system works, open the file and check. The habit *is* the skill.
- **Shape over language.** You'll read Python and Kotlin (the spine and examples) and write JavaScript (the notes-service) — because architecture is about structure, which survives the choice of language.

---

## Part I — IT-Infrastructure Foundations (Sessions 01–05)

### Session 01: Introduction to 3rd Semester

*Source: `01._intro_3rd_semester/README.md`*  
**ITA Software Architecture 2026 Fall | ~1.5–2 hours, after the shared 3rd-semester welcome | Toolkit setup (hands-on)**

> The shared welcome covered the semester, the schedule, and your groups. This is where *this* course starts. This semester you'll spend more time **reading** code with an AI coding agent than writing it from scratch — that's the method, not a gimmick. Today isn't teaching yet: it's getting the tool onto your laptop and watching it work for the first time.

#### Before Class

- No preparation for this class.

#### Today's Teachings

##### Part 1 — Why an agent, and why reading over writing (10 min) — blackboard
Architecture is easiest to see in large, real systems — and the fastest way to learn to spot it is to read real systems yourself, with help. With an AI coding agent we can open, search, and get explanation of a codebase far faster than you can alone, but we only learn something if we keep checking its claims against the actual code. That checking habit starts today and runs the whole semester.

A quick look at where this is going — two real systems the semester anchors on. Just the shape for now, no explanation; that's the rest of the semester:
- [`mistral-vibe-ek-ita`](https://github.com/Ek-Ita-Swa-Iti/mistral-vibe-ek-ita)
- [`Gitea`](https://github.com/go-gitea/gitea)

##### Part 2 — The semester at a glance (10 min) — blackboard
Before we install anything, the map of what's ahead:

```mermaid
flowchart LR
    A["Session 2–5<br/><b>IT-infrastructure foundations</b><br/>hands-on, keyboard-first<br/>→ mandatory group assignment<br/>hand-in 17/9, Wiseflow<br/>(written feedback on Wiseflow)"]
    B["Session 6–13<br/><b>Architecture teaching, part 1</b><br/>vocabulary, quality attributes,<br/>layered → hexagonal, REST,<br/>contracts, data, caching"]
    C["Session 14–17<br/><b>Mid-semester project</b><br/>modular monolith<br/>demo + feedback: Lasse & Claus"]
    D["Session 18–21<br/><b>Architecture teaching, part 2</b><br/>event-driven, microservices,<br/>security, documentation"]
    E["Session 22–29<br/><b>Exam project</b><br/>real customer — map their<br/>architecture, design, implement,<br/>defend your own<br/>combined exam"]
    A --> B --> C --> D --> E
    classDef yellowBg fill:#ffe066,stroke:#333,color:#000
    class A,B,C,D,E yellowBg
```

Once we're past the foundations block, every teaching session follows the same rhythm: before class → compare notes with a partner → today's teachings, anchored on a real codebase → an in-class exercise → after class, ask your agent a question and verify it against the code yourself.

The full session-by-session breakdown lives in `curriculum.md`, in the repo root — worth bookmarking.

##### Part 3 — Install Mistral Vibe (25 min) — keyboard
Mistral Vibe is this semester's primary agent — the one every later session assumes is already working. Official quickstart: <https://docs.mistral.ai/mistral-vibe/terminal/quickstart>.

**macOS / Linux:**

```bash
curl -LsSf https://mistral.ai/vibe/install.sh | bash
```

**Windows (PowerShell):** install `uv` first, then Vibe with it:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```powershell
uv tool install mistral-vibe
```

On first launch, Vibe creates `~/.vibe/config.toml` and asks for an API key. Create one at <https://console.mistral.ai/codestral/cli> and paste it in — it's saved to `~/.vibe/.env`.

##### Part 4 — Other agents in the wild (10 min) — blackboard + discussion
Mistral Vibe is what this course standardises on, but it isn't the only CLI coding agent out there. **Claude Code** (Anthropic) is another example of one you might wanna use — some of you may end up preferring it, and comparing two tools against the same codebase is a good habit anyway. Beyond those two, the field moves fast: **[Cursor's CLI](https://cursor.com)**, **[GitHub Copilot CLI](https://github.com/features/copilot)**, **[Aider](https://aider.chat)**, **[Codex](https://openai.com/codex)**, **[Gemini CLI](https://geminicli.com/)**, **[Qwen Code](https://github.com/QwenLM/qwen-code)**, and others, with new ones shipping constantly. They differ in interface but converge on the same idea — an LLM that reads your code, plans, and runs commands, while you check its work. If you want to set one up alongside Vibe, do it on your own time; that's not today's task.

##### Part 5 — Demo: watch an agent read a codebase it's never seen (20 min) — instructor demo
Let's point Vibe at a real, unfamiliar codebase and ask something like: *"what does this project do, and how is it organised?"* Watch what it actually does — it opens files, searches, and reads, out loud, the same way you would. No magic. (You'll get a proper, hands-on tour of this exact codebase in Session 6 — today is just a first look.)

##### Part 6 — First contact: you try it (15 min) — keyboard
Point Vibe at any project already on your laptop — something from an earlier semester, a personal repo, whatever you've got. Ask it one plain-English question: *"what does this do?"* is plenty. Nothing to hand in — the only goal is that it works, and that you've seen it work, before the semester needs it to.

You can choose a repository of your own preference, or you can try one of these. `git clone` it, `cd` into the folder, and type `vibe`.

- **[Flask](https://github.com/pallets/flask)** — a small, well-known Python web framework.
- **[Express](https://github.com/expressjs/express)** — a small, well-known Node.js web framework.
- **[Ktor](https://github.com/ktorio/ktor)** — a Kotlin web framework (the same one you'll use hands-on in Sessions 8 & 9).

##### Part 7 — This repo is yours to improve too (5 min) — blackboard
Everything you're reading — this README, every session's material — lives in a public GitHub repo: `EK_ITA_SWA_2026_fall`. If you spot a typo, a broken command, a dead link, or a section that's just unclear, **fork it and open a pull request.** Not required, not graded — genuinely useful if you do it, and a first taste of the fork → branch → PR workflow you'll use constantly as a developer.

##### Wrap (5 min)
Session 2 goes hands-on with the terminal itself — the same commands your agent has been quietly running underneath all session. **Before then:** install **Docker Desktop** — same idea as today's install, but budget extra time; it sometimes needs a reboot or a virtualization setting enabled first.

#### Optional

- [optional] Mistral Vibe quickstart — <https://docs.mistral.ai/mistral-vibe/terminal/quickstart>.
- [optional] Claude Code quickstart — <https://docs.claude.com/en/docs/claude-code>.
- [optional] Claude Code 101 (Anthropic course) — <https://anthropic.skilljar.com/claude-code-101>.

---

### Session 02: Terminal, Linux & Git

*Source: `02._terminal_linux_git/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours | Foundations block (hands-on)**

> The terminal is the control panel for everything you'll do this semester — running the codebases, the AI agent, Docker, all of it. Today you get a real Linux machine (running in a container on your laptop), learn to move around it from the command line, and start saving your work with Git. No slides where we can avoid them: you'll be at the keyboard most of the time.

#### Learning Goals

- Run a **Linux machine in a container** via Docker Desktop and reach a terminal inside it.
- Navigate a Linux filesystem: paths, directories, listing, reading files.
- Create, copy, move, and delete files and directories from the shell.
- Read and change **file permissions** — `rwx` for user/group/other, and `chmod +x`.
- Install software with a **package manager** (`apt`) — and recognise the same idea across OSes (`brew`, `choco`) and inside a `Dockerfile`.
- See how the **Mistral-Vibe** agent runs the *same* terminal commands you're learning — and use that to read and verify what it does.
- Use **Git** to save and push your work — clone, commit, push (by doing, not by theory).

#### Before Class

- Install **Docker Desktop** (Windows/macOS/Linux) and make sure it starts.
- Have a **GitHub account** and be logged in.
- Have **Mistral-Vibe** installed (from Session 1).
- That's it — your Linux environment is set up *in class*.

#### Today's Teachings

##### Part 1 — Your Linux playground (25 min)
We don't install Linux on your laptop — we **run it in a container** so everyone has the *exact same machine*. Today, Docker is just the delivery mechanism; you'll learn how it actually works in Session 5.

In your Terminal or PowerShell, paste in the following command:

```bash
docker run -d --name webtop -p 3000:3000 --shm-size=1gb lscr.io/linuxserver/webtop:ubuntu-mate
```

Then open **http://localhost:3000** in your browser — that's a full Ubuntu MATE desktop running in the container. Open its **Terminal** app. Everything below happens *in that terminal*.

> **Mental model:** the desktop in your browser is a separate Linux computer. Your laptop is just the screen and keyboard. When we "stop the container" the machine is gone — so we'll use Git to save anything we want to keep.

**Stopping and deleting the container.** When you're done for the day (or want a completely fresh machine), open Docker Desktop, find `webtop` under **Containers**, click **Stop**, then **Delete** to remove it entirely. Next time you want the playground back, just re-run the `docker run` command above.

##### Part 2 — Where am I? Navigating the filesystem (30 min) — blackboard + keyboard
The Linux file system:

```
/
├── bin
├── home
├── etc
├── var
├── tmp
├── usr
└── lib
```

The three questions you ask constantly:

- **Where am I?** `pwd`
- **What's here?** `ls`, `ls -l`, `ls -la`
- **How do I move?** `cd`, `cd ..`, `cd ~`, absolute (`/home/abc`) vs relative (`../docs`) paths.

Reading files without opening an editor: `cat`, `less`, `head`, `tail`. Getting help: `man ls`, `ls --help`. Glob patterns: `ls *.txt`, `ls report-??.md`.

##### Part 3 — Making changes: files & directories (30 min) — keyboard
`mkdir`, `touch`, `cp`, `mv`, `rm` (and the danger of `rm -r`). The tab-completion habit. Then **permissions**: what `rwx` means for user/group/other, reading `ls -l` output, and `chmod +x script.sh`.

##### Part 4 — Getting software onto the machine: package managers (15 min) — keyboard
You've got a Linux machine — but how does *new software* get onto it? Not by hunting the web for random files: a **package manager** installs a program (and everything it depends on) from a trusted repository, in one command.

On this Ubuntu container that's **`apt`**:

```bash
sudo apt update            # refresh the list of available packages
sudo apt install tree      # install the "tree" program and its dependencies
tree                       # ...now it's there
```

> **A note on `sudo`:** `sudo` ("superuser do") runs a single command with administrator privileges. It's the everyday safety habit on Linux — you work as a normal user, and only reach for `sudo` on the one command that needs elevated rights, like installing software or touching system files. You'll see it prefixed on package-manager commands on almost any real Linux machine.

- **Every OS has one, same idea, different name:** `apt` (Debian/Ubuntu), **Homebrew** `brew` (macOS), `choco`/`winget` (Windows). This is how you got Docker/Git onto your laptop, whether you noticed or not.
- **The forward link:** installing software is a *repeatable, scriptable* step — which is exactly what a **`Dockerfile`** does when it says `RUN apt-get install …` or `RUN pip install …` (Session 5). No manual click-through; the recipe installs it every time.

> Language package managers — **`pip`** (Python), **`npm`** (Node) — are the same idea one level up: they install *libraries for a project* rather than *programs for the machine*.

##### Part 5 — The agent speaks terminal: Mistral-Vibe (25 min) — demo + keyboard
You installed **Mistral-Vibe** on your laptop last session — but webtop is a *separate* Linux machine (remember the mental model from Part 1), so it isn't there yet. Install it in this container first:

```bash
curl -LsSf https://mistral.ai/vibe/install.sh | bash
```

Same one-liner as Session 1. On first launch it'll ask for an API key again (`~/.vibe/config.toml` is fresh in this container) — reuse the one you created last time.

Here's the thing worth seeing today: an AI coding agent has no magic access to your machine — it gets work done by **running the same terminal commands you just learned** (`ls`, `cd`, `cat`, `grep`, `find`, …), reading the output, and deciding what to do next. So the terminal isn't *replaced* by the agent — it's the language you both speak, and it's how you check the agent's work.

**Set up a demo directory:**

```bash
mkdir -p ~/hunt/{docs,config,logs,archive/old}
echo "Start here. Your next clue is in config/secret.txt." > ~/hunt/docs/start.txt
echo "Nice work. Final step: make archive/old/prize.sh executable, then run it with ./prize.sh" > ~/hunt/config/secret.txt
printf '#!/usr/bin/env bash\necho "You found and ran the script. Commit this output."\n' > ~/hunt/archive/old/prize.sh
# prize.sh has NO execute bit — students must 'chmod +x' it before running ./prize.sh
echo "ada,lovelace" > ~/hunt/docs/people.csv
```

**Demo (instructor):** point Mistral-Vibe at `~/hunt` and give it a plain-English task — *"what files are in here?"*, *"find the file that mentions Ada"*, *"show me what config/secret.txt says."* Watch the **commands it runs** and name each one out loud: that's the `ls` you learned, that's `find`, that's `grep`, that's `cat`.

**Hands-on cross-reference (you):** for each task, **do it yourself first**, then ask Vibe to do the same, and compare the command it used to yours:

| You type | You ask Vibe | Same command underneath |
|---|---|---|
| `ls -la ~/hunt` | "list everything in hunt, including hidden files" | `ls` |
| `grep -ri "ada" ~/hunt` | "find the file that mentions Ada" | `grep` |
| `cat ~/hunt/config/secret.txt` | "what does secret.txt say?" | `cat` |
| `find ~/hunt -name "*.sh"` | "find all the shell scripts" | `find` |

**The point — verification, not magic:** because you know these commands, you can *read* what the agent did and **check it yourself** (`ls`, `cat`) instead of taking its word. That habit — direct the agent, then verify against the real thing — is one you'll use all semester. (Later you'll even read the *code* of a tool like this; today you just watch it speak terminal.)

##### Part 6 — Saving your work with Git (40 min) — keyboard, no theory
You'll lose the container eventually, so put your work somewhere permanent. First, on github.com: create a **new, empty repository** under your own account (no README/license needed — you'll push into it). Copy its URL.

Then, in your webtop terminal:

```bash
git clone <your-new-repo-url>  # get a copy
cd <repo-name>
```

**Install `nano`** — it's not preinstalled in this container:

```bash
sudo apt install nano
```

Write a README:

```bash
nano README.md
```

Type a line or two, then save and exit (`Ctrl+O`, `Enter`, `Ctrl+X`). Then, purely the workflow:

```bash
git status                     # what changed?
git add .                      # stage the changes
git commit -m "session 2 work" # save a snapshot
git push                       # send it to GitHub
```

**Authenticating with GitHub.** `git push` will ask for a username and password — but GitHub no longer accepts your account password here. You need a **personal access token (PAT)** instead:

1. On github.com: **Settings → Developer settings → Personal access tokens → Tokens (classic)** → **Generate new token**. Give it the `repo` scope and an expiry, then **copy the token** — you only see it once.
2. When `git push` prompts for a password, paste the token instead of your GitHub password.
3. So you don't have to paste it every time: `git config --global credential.helper store` caches it after the first successful push.

##### Part 7 — Wrap-up (10 min)
The cheat-sheet of today's commands:

- **Getting the machine running** (Part 1): `docker run`
- **Navigating** (Part 2): `pwd`, `ls`, `ls -l`, `ls -la`, `cd`, `cd ..`, `cd ~`, `cat`, `less`, `head`, `tail`, `man`, `ls --help`
- **Making changes** (Part 3): `mkdir`, `touch`, `cp`, `mv`, `rm`, `rm -r`, `chmod`, `chmod +x`
- **Installing software** (Part 4): `sudo apt update`, `sudo apt install`
- **Mistral-Vibe** (Part 5): `curl ... | bash` (install), `vibe`
- **Git** (Part 6): `git clone`, `git status`, `git add`, `git commit -m`, `git push`

Why this matters: every later session (Docker, the codebases, the AI agent) assumes you can move around a shell without thinking about it — and, as you saw, the agent runs these very commands, so reading them is how you stay in control.

#### Exercise (in class)

##### Download these files

In your Linux application, `cd` into the `/tmp` folder. Then use the commands:

```bash
wget https://raw.githubusercontent.com/techkea/f23/master/materialer/unix_exercises/ex1.acc
wget https://raw.githubusercontent.com/techkea/f23/master/materialer/unix_exercises/ex1.dat
wget https://raw.githubusercontent.com/techkea/f23/master/materialer/unix_exercises/orphans.sp
```

Notice that `wget` might not be installed on your system. If not, you have to install it first. You can play around with these files as much as you like. If you change or destroy them, just download them again.

Note: it is not all commands that have been covered in class or the material, so you will have to search for how to solve some of the problems. You are welcome to work together, but you all have to do the exercises individually.

##### Exercises

1. Start by creating a directory (folder) where all the exercise files will be placed.
2. Create a file with the name `to_be_deleted.txt`.
3. Delete the file `to_be_deleted.txt`.
4. Move the 3 exercise files into this directory.
5. Use a text editor (`nano`) to create a file called `mycommands.txt` where you write all commands and observations you make in the following exercises. Use copy/paste to copy the commands from the terminal into your text file.
6. First, list the files in the directory.
7. Copy `ex1.acc` to `myfile.acc`.
8. Look at the content of both files to ensure they are identical.
9. Copy `ex1.dat` to `myfile.acc`.
10. Check that the content of `myfile.acc` changed.
11. Delete `myfile.acc`.
12. Make a directory `test` and move the three files to it.
13. Make a directory `data` and move the three files to that instead.
14. Remove the `test` directory.
15. Change directory to `data` and confirm that you succeeded.
16. Go back to the home directory or work directory afterwards.
17. Make three new directories called "newtest" — one inside the other, like a Russian doll.
18. Move the `data` directory to the innermost "newtest" directory.
19. Confirm that the three files are moved along with the `data` directory.
20. Copy the three files to your home (your top) directory.
21. Remove all "newtest" directories and the data inside them, with a single command.
22. Count the lines in `ex1.acc` and `ex1.dat`.
23. Concatenate `ex1.acc` and `ex1.dat` into the file `ex1.tot`, i.e. copy the content of two files into one new file. Verify that all gene IDs come first, followed by numerical data.
24. Merge/paste `ex1.acc` and `ex1.dat` together into `ex1.tot`, thus destroying the old file. Verify that corresponding gene IDs and numerical data are put on the same line.
25. Extract (`cut`) SwissProt ID and the 3rd numerical data column (columns 1 and 5) from `ex1.tot`. Put the results into a file `ex1.res`.
26. Find the 3 SwissProt IDs in `ex1.res` which have the largest number(s) in column 2, i.e. the top 3 entries.

_(c) 2016 by Peter Wad Sackett, pws@cbs.dtu.dk (ed. clbo@kea.dk 2019)_

#### After Class

- Re-run the whole setup from scratch once on your own (new container → terminal → clone → commit → push) so it's muscle memory.
- Skim your command cheat-sheet; you'll use all of it next week.

#### Optional

- [optional] *The Linux Command Line* by William Shotts (free online) — chapters 1–4 cover everything today and more.
- [optional] The interactive `https://gitimmersion.com` walk-through if you want extra Git reps.

---

### Session 03: The Command Line — Pipes & HTTP

*Source: `03._bash_and_http/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours | Foundations block (hands-on)**

> The Unix idea: small tools that each do one thing, joined together. Today you'll learn to *compose* commands with pipes to answer real questions about data. Then you'll meet `curl` and just enough **HTTP** to talk to a web service from the terminal — reading a resource, sending one, and attaching a token so the server knows who you are.

#### Learning Goals

- Understand **stdin / stdout / stderr** and wire commands together with **pipes** and **redirection**.
- Use the core text tools — `grep`, `sort`, `uniq`, `wc`, `cut`, `find`, and a little `awk` — to slice data.
- Use **`curl`** to make HTTP requests; read methods, status codes, headers, and JSON.
- Send an **authenticated request** — a bearer token in a header, read from an environment variable, never committed.

#### Before Class

- Have your **webtop Linux container** from Session 2 running, with a terminal open.
- Have your Git repo cloned inside it (you'll commit today's work).

#### Today's Teachings

> Today everything runs **inside the webtop container (Docker container)** from Session 2, not "on" your laptop.

##### Part 0 — Warm-up (10 min)
Quick recap of last week's navigation — `pwd`, `ls`, `ls -l`, `ls -la`, `cd`, `cd ..`, `cd ~`, `cat`. Then pull down today's data — a real-ish web-server **access log** (~300 lines) and a small **CSV** — into a fresh folder:

```bash
mkdir -p ~/session-03 && cd ~/session-03
base=https://raw.githubusercontent.com/Ek-Ita-Swa-Iti/EK_ITA_SWA_2026_fall/master/03._bash_and_http/session-03
curl -sO "$base/access.log" -O "$base/data.csv"
ls -l                 # access.log, data.csv
head -3 access.log    # IP - - [date:time] "METHOD path" status
```

Every command below works on these two files. One log line looks like:

```
203.0.113.7 - - [10/Oct/2026:13:40:37] "POST /api/checkout" 503
```

— the fields are space-separated, so the client IP is `cut -d' ' -f1` and the timestamp is field 4.

##### Part 1 — Streams, pipes & redirection (30 min) — blackboard + keyboard
Every program has three streams — **stdin** (input), **stdout** (normal output), **stderr** (error messages).

Try it with `cat`:

```bash
cat data.csv    # a filename → cat reads the file; contents go to stdout
cat             # no filename → cat reads stdin (type a line, Enter; Ctrl+D to stop)
cat nope        # can't open it → "cat: nope: No such file or directory" to stderr
```

Both land on your screen by default, so they look the same — but they're *separate* channels. That separation is what lets you capture or send one somewhere without the other. Two ways to do that:

- **Pipe** `|` — feed one command's stdout into the next command's stdin: `cat access.log | wc -l`.
- **Redirect** `>` (overwrite), `>>` (append), `<` (read from a file): `ls > files.txt` writes the listing into a file instead of the screen.

The Unix philosophy: don't hunt for one big command — *chain small ones*.

##### Part 2 — The text toolkit (40 min) — keyboard
Each tool, tried on `access.log` (and `data.csv` for the CSV example):

```bash
grep '"POST' access.log                 # find lines matching a pattern
grep -c ' 404$' access.log              # ...or just count them  (-c)
wc -l access.log                        # count lines → 300 requests

cut -d' ' -f1 access.log                # cut out a field: space-separated, field 1 = IP
cut -d',' -f2 data.csv                  # comma-separated, field 2 = country

cut -d' ' -f7 access.log | sort | uniq -c   # sort, then uniq -c = a tally (per status code)
cut -d' ' -f7 access.log | sort -n          # sort -n = numeric order; add -r to reverse it

find ~ -name '*.log'                     # locate files by name
awk '{print $1, $7}' access.log          # print fields by number ($1 = IP, $7 = status)
awk '$7 >= 500' access.log               # ...or filter: only server-error lines
```

`uniq` only collapses *adjacent* duplicates — that's why it's always `sort | uniq`.

**"The 5 busiest IPs":** build it one stage at a time, re-running as it grows:

```bash
cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head -5
```

**Exit codes** (`echo $?`), env vars (`echo $HOME`, `export`), and `PATH`.

##### Part 3 — Talking to the web with curl + HTTP (35 min) — keyboard
`curl` fetches URLs. Just enough HTTP to use it — against the **GitHub API** (`api.github.com`): no key for reads, a **token** for writes.

**Reads — `GET`:**

```bash
curl https://api.github.com/users/torvalds              # fetch a resource as JSON
curl -s https://api.github.com/repos/torvalds/linux     # -s = quiet (drop the progress meter)

curl -I https://api.github.com/users/torvalds           # -I = headers only: status line, content-type, x-ratelimit-*
curl -s -o /dev/null -w "%{http_code}\n" https://api.github.com/users/torvalds          # just the status → 200
curl -s -o /dev/null -w "%{http_code}\n" https://api.github.com/users/no-such-user-xyz  #                 → 404

curl -s https://api.github.com/users/torvalds | grep -E '"(login|name|public_repos)"'  # pipe JSON into the Part-2 tools
```

**Writes — `POST`, with your identity attached.** A `POST` that changes something needs a token. Reuse the **personal access token from Session 2** (classic, `repo` scope), in an environment variable so it never lands in a file:

```bash
export TOKEN=ghp_xxxxxxxxxxxx     # paste your Session 2 token at the prompt — never into answers.sh

curl -s -o /dev/null -w "%{http_code}\n" -X POST https://api.github.com/user/repos   # → 401: no token, GitHub can't tell who you are

curl -s -X POST https://api.github.com/user/repos \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "s3-api-test", "private": true}' \
  | grep -E '"(full_name|html_url)"'   # → 201 Created — refresh github.com, the repo is really there
```

Delete `s3-api-test` from its **Settings → Danger Zone** when you're done (the `repo` scope creates repos but can't delete them).

- **Methods:** `GET` reads, `POST` sends (`-d '{...}'` is the body).
- **Status codes:** `200` ok, `201` created, `401`/`403` not allowed, `404` missing, `500` server broke.
- An authenticated call also lifts the rate limit from **60 to 5000 requests/hour** — the fix if you hit `403 {"message": "API rate limit exceeded"}`.

> A preview, not the full story — we design HTTP APIs properly later. Today: *poke* a web service from the terminal.

##### Part 4 — Wrap-up (10 min)
Two threads, recapped: compose small tools with pipes to answer questions about data; and use `curl` to talk to a web service over HTTP — reads, writes, and a token that says who you are. Commit today's work (no secret in the file).

#### Exercise (in class)

Using **only the terminal**, save your commands to a file and push:

- From the log: total requests, error count, the 5 busiest IPs, the busiest hour.
- From the CSV: extract a column, sort it, count unique values.
- With `curl`: fetch from the **GitHub API**, show its status code, and extract one field from the JSON.
- Make one **authenticated request** using a token in an `Authorization` header, with the token read from an **environment variable** (not written in the file).
- Save commands in `answers.sh` (commented) and **push to GitHub** — with no secret in the file.

#### After Class

- Re-solve two exercise questions a *different* way (same answer, different tools).
- In one sentence: how does the GitHub API know a `POST` came from *you* and not someone else — and where does the token that proves it live?

#### Optional

- [optional] *The Linux Command Line* (Shotts), Part 2 — redirection, pipes, text tools.
- [optional] Skim `man curl` EXAMPLES — there's a lot `curl` does that we didn't touch.

#### Sub-folder Summary: `03._bash_and_http/session-03/`

- **Files:**
  - `access.log` (300 lines, ~19 KB): Synthetic web-server access log in space-separated Common Log–like format: `<IP> - - [<DD/Mon/YYYY:HH:MM:SS>] "<METHOD> <path>" <status>`. Contains realistic traffic including static assets, `/api/products`, `/api/checkout`, `/login`, and security probes like `GET /.env` (`404`) and `GET /admin` (`403`). Status code distribution across the 300 requests: `200` (186), `301` (7), `304` (38), `400` (3), `401` (3), `403` (7), `404` (28), `500` (22), `503` (6) — giving 69 total `4xx`/`5xx` errors (41 `4xx`, 28 `5xx`).
  - `data.csv` (43 lines: header `name,country` + 42 rows): Famous computer scientists and their two-letter country codes (`fi`, `nl`, `uk`, `dk`, `us`, `ch`, `fr`, `ca`, `no`, `se`, `jp`), intentionally containing duplicate entries (e.g., `linus,fi`, `bjarne,dk`, `guido,nl`, `radia,us`) so `cut -d',' -f2 | sort | uniq -c` produces meaningful counts.
- **What we learned working with these files:** Composing Unix pipelines (`cut`, `grep`, `awk`, `sort | uniq -c | sort -rn | head`), understanding field delimiters (space vs comma), why `sort` must precede `uniq`, and why credentials/tokens live in environment variables (`$TOKEN`) rather than committed scripts (foreshadowing Session 20).

---

### Session 04: Networking — How Services Talk

*Source: `04._networking/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours | Foundations block (hands-on)**

> Every architecture you'll read this semester is really *services talking over a network* — a browser to a server, a server to a database, one microservice to another. Today we open that up: what a **port** is, how a name becomes an address (**DNS**), how a request actually finds a server, and — the part that shapes every distributed design — **why the network is unreliable**. Keyboard-first; you'll watch real requests succeed and fail.

#### Learning Goals

- Explain the **client–server model** and trace a request's round-trip: name → address → port → process → response.
- Understand **ports and listening processes**, and the difference between `localhost`, `0.0.0.0`, and a real address.
- Resolve names to addresses with **DNS**, and know why services address each other by *name*, not number.
- Reason about **network failure** — latency, timeouts, connection-refused, partial failure — and why it makes distributed systems hard.

#### Before Class

- Your **webtop Linux container** from Session 2 running, with a terminal open and your Git repo cloned inside it.
- That's it — we build on the `curl` you met in Session 3.

#### Today's Teachings

##### Part 0 — Warm-up (10 min)
Last week you ran `curl https://api.github.com/...` and got JSON back. *Between pressing Enter and the reply arriving, what actually happened?*

##### Part 1 — The client–server model & a request's journey (30 min) — blackboard

**The shape.** A **client** wants something from a **server**; they exchange messages over a network.

> *Diagram (`img/client-server-model.webp`): Clients — a laptop, a phone, a desktop — all send requests through the Internet to a single server, which sends responses back.*

Every client (a browser, a phone app, another service, `curl`) sends a **request** and gets a **response** back. "The Internet" in the middle stands for all the network hops the message actually crosses. That is the mental model for the rest of the semester: **an architecture is boxes (processes) connected by these request/response wires.**

**The journey.** How does one request actually get there and back? It can be modelled in these four steps:

> *Diagram (`img/request-journey-dns.png`): A user asks a DNS server for a domain's address; the DNS server replies with the web server's IP; the user then makes an HTTP request to that IP, and the web server responds with the data.*

A web server does not have a name, it has an **IP address**. The name is just a lookup key — easier for people to remember than an IP address.

1. **Name → address.** `api.github.com` isn't a place. The client asks a **DNS server**: *what's the IP for this name?*
2. The DNS server **replies with the IP address** of the machine you actually want.
3. **Address → port → process.** The client now makes its **HTTP request straight to that IP**, on a **port** (`:443` = HTTPS, `:80` = HTTP, `:22` = SSH). An IP reaches a *machine*; the port picks the *program* on it.
4. A program is **listening** on that port, handles the request, and the server **responds with the data** — back down the same connection.

##### Part 2 — Ports & listening processes (35 min) — keyboard, the set-piece

> **Today's hands-on parts (2, 3, 4, 5) all run *inside the webtop container*, not on your laptop** — the same terminal you used in Sessions 2–3. `python3`, `curl`, and `getent` are Linux tools that live in the container, and `localhost` here means *the container itself*, not your host machine. Mixing up the two machines is the easiest way to confuse yourself today — if a command behaves oddly, first check which machine your terminal is on.

Make a server appear and talk to it:

```bash
python3 -m http.server 8000        # this container is now a web server on port 8000
curl http://localhost:8000         # talk to it from inside the same container
# ...or open http://localhost:8000 in the browser inside the webtop desktop
```

- **A port is a door a process listens on.** Only one process per port — try starting a second server on `8000` and read the *"address already in use"* error.
- **`localhost` vs `0.0.0.0` vs a real address:** `localhost` (127.0.0.1) is "only this machine"; `0.0.0.0` means "accept from anywhere." Start the server on each and see who can reach it.
- Kill it and watch `curl` fail — the door is closed now (foreshadows Part 5).

##### Part 3 — Names: DNS (25 min) — keyboard
Where does `localhost` — or `api.github.com` — come from?

```bash
getent hosts localhost             # a local name → /etc/hosts, no DNS
getent ahosts api.github.com       # a real name → DNS lookup; often several IPs for one name
```

- **`getent hosts` / `getent ahosts <name>` resolve a name the way any program does.** They follow the system's name-resolution order (`/etc/nsswitch.conf`): the local `/etc/hosts` file first, then **DNS**. `localhost` comes straight from the file (`127.0.0.1`, no network); `api.github.com` has to ask DNS — and a busy site usually answers with **several IPs for one name**, which is load balancing glimpsed in the wild. (`getent ahosts api.github.com | awk '{print $1}' | sort -u` — a Session 3 pipe — trims it to the distinct IPs.)
- The dedicated DNS tool is **`dig`** (`dig +short api.github.com`) — worth knowing the name — but it currently crashes in this webtop image, so we use `getent` today.
- A **hostname** is a stable name; the **IP** behind it can change. That indirection is what lets you move or scale a service without callers changing their code.

##### Part 4 — Remote machines (15 min) — keyboard
Reaching *another* machine is just the same round-trip to a different address. SSH is one such service (port 22): `ssh user@host` opens a shell on the far side; the terminal skills from S2 work identically there.

**Try it.** From your webtop terminal:

```bash
sudo apt install openssh-client          # if `ssh` isn't already there

ssh student@<ip-on-the-board>             # password is on the board; first time, type "yes" to trust the host
hostname                                  # not your webtop — a machine somewhere else
cat /etc/os-release                       # a real cloud Ubuntu box
uptime                                    # how long this VM has existed (not long)
exit                                      # back to your webtop

ssh student@<ip-on-the-board> hostname    # SSH can also run one command without opening a shell
```

The point: nothing about "remote" is special — it's the same **name → port → process → response** as Part 1, just to an address that happens to be in another country.

##### Part 5 — The network is unreliable (25 min) — blackboard + demo — the payoff
Everything above assumed the request arrives. It often doesn't:

```bash
curl --max-time 3 http://localhost:9999          # nothing listening → connection refused
curl --max-time 3 https://httpbin.org/delay/10   # too slow → timeout
```

- **Failure modes:** connection refused (no one home), timeout (too slow / lost), and the nasty one — **partial failure** (the request arrived and did its work, but the *reply* was lost, so the caller can't tell).

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: POST /charge (a payment)
    Note over S: the server does the work —<br/>the card is charged
    S--xC: reply lost on the way back
    Note over C: no response before the timeout.<br/>did it work? can't tell.<br/>retry and risk charging twice?
```

- **The punchline:** a network call is *not* a function call. This single fact drives retries, timeouts, idempotency, and every hard trade-off in the distributed half of this course. **Session 18 (events)** and **Session 19 (microservices)** are, in large part, about living with this.

##### Part 6 — Wrap-up (10 min)
The cheat-sheet: name → address → port → process → response, over a network that can drop any of it. Commit today's notes/commands.

```mermaid
flowchart LR
    C["Client"] -->|"1. name to IP (DNS)"| S["Server process<br/>(listening on a port)"]
    S -->|"2. response"| C
```

Every arrow can be slow (**latency**), **refused** (nothing listening), or silently **dropped** (partial failure) — that's the whole distributed half of the course in one picture.

#### Exercise (in class)

Using only the terminal, save your commands to `answers.sh` and push:

- Start a server (`python3 -m http.server`) on a port of your choice, and fetch it with `curl`.
- Resolve two public hostnames with `getent ahosts`; note that one has several IPs (that *is* load balancing).
- Trigger **two** different network failures on purpose (a refused connection and a timeout) and record what `curl` reports for each.
- One sentence: *why can't the client tell a "lost reply" apart from a "server never did the work"?*
- **Commit and push** to your repo.

#### After Class

- In one sentence: what does DNS give you that hard-coding an IP wouldn't?
- **Next week is Docker + the group assignment** — make sure Docker Desktop still runs on your laptop.

#### Optional

- [optional] *Computer Networking: A Top-Down Approach* — Chapter 1 only, for the request-journey picture.
- [optional] Julia Evans' *How DNS works* zine and her *networking* comics — friendly and concrete.
- [optional] *Fallacies of Distributed Computing* — the classic list; skim it and keep it in mind all semester.

---

### Session 05: Docker, Compose & the Cloud

*Source: `05._docker_compose/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours | Foundations block (hands-on) | Mandatory group assignment issued**

> In Session 2, 3 and 4 you *used* a container without knowing how it worked. Today you open the box: images, building your own with a `Dockerfile`, and running several containers together with `docker compose` — the exact tooling every later session uses to run code. Then we step back and ask *where* containers actually run in the real world: your own servers, or the **cloud** — and weigh the trade-offs. The session closes by handing out the **mandatory group assignment**.

#### Learning Goals

- Explain the difference between an **image** and a **container**, and the container lifecycle.
- Write a **`Dockerfile`** and build an image from it.
- Run a container: ports, volumes, environment variables, logs, `exec`.
- Use **`docker compose`** to define and run a multi-service app.
- Read the `docker-compose.yml` files you'll meet in the rest of the semester.
- Explain where containers **run in production** (on-prem vs cloud), the cloud service models (**IaaS / PaaS / SaaS**), and **reflect on the pros and cons of cloud computing** versus other paradigms and business models.

#### Before Class

- Docker Desktop installed and running (you've used it since Session 2).
- **A change of machine:** today you work on your **laptop** directly, *not* inside the webtop container — Docker runs on the host, and webtop can't run Docker inside itself.
- Your Git repo cloned **on your laptop**. If you only ever cloned it inside webtop (Sessions 2–4), `git clone` it again on the host now — you'll commit a Dockerfile and a Docker-compose file today.

#### Today's Teachings

##### Part 0 — Callback (10 min)
Remember the webtop container from Session 2? Today we learn what actually happened when you ran it — and you'll build your own. Note the switch: Sessions 2–4 lived *inside* that container; today you're back on your **host laptop**, because that's where Docker itself runs.

##### Part 1 — Images vs containers (30 min) — blackboard
The core distinction, on the board:

- An **image** is a frozen, read-only template (like a class).
- A **container** is a running instance of an image (like an object).
- **Layers:** images are built in stacked layers; that's why builds are cached and fast.
- **Lifecycle:** `docker run` → running → `stop` → `start` → `rm`. A stopped container still exists until you remove it.

Hands-on: `docker pull`, `docker run`, `docker ps`, `docker ps -a`, `docker stop`, `docker rm`, `docker images`.

##### Part 2 — Building your own image (40 min) — keyboard
Grab a tiny script to containerise — a log summariser built from Session 3 pipeline moves:

```bash
mkdir -p ~/session-05 && cd ~/session-05
base=https://raw.githubusercontent.com/Ek-Ita-Swa-Iti/EK_ITA_SWA_2026_fall/master/05._docker_compose/session-05
curl -sO "$base/report.sh" -O "$base/sample.log"
bash report.sh              # run it on the host first — 50 requests, 10 errors, top IPs
```

A `Dockerfile` is a recipe that packages that script into an image. The instructions you need:

```dockerfile
FROM debian:stable-slim         # start from a tiny base image
WORKDIR /app                    # working directory inside the container
COPY report.sh sample.log ./    # copy your files in
RUN chmod +x report.sh          # a build step — make the script executable
CMD ["./report.sh", "sample.log"]   # what to run when the container starts
```

`docker build -t myreport .` then `docker run myreport` — the same report, now from inside a container. Then the run-time essentials, each tried live:

- **Ports:** `-p 8080:8080` — map a container port to your laptop (matters once something *listens*, like the compose services in Part 3).
- **Volumes:** `-v $(pwd)/data:/data` — share a folder; data survives the container, and you can feed `report.sh` a real log without rebuilding.
- **Environment:** `-e KEY=value`. **Logs:** `docker logs <name>`. **Get a shell inside:** `docker exec -it <name> bash`.

##### Part 3 — Many containers: docker compose (40 min) — keyboard, the set-piece
Real systems are more than one container. `docker compose` describes them in one file:

```yaml
services:
  app:
    build: .                     # your script's image
    environment:
      TARGET: http://web         # how app finds web — by service name
    depends_on:
      - web
  web:
    image: nginx:alpine          # a service you pull, not build
    ports:
      - "8080:80"                # reachable from your laptop too
```

- `docker compose up --build` — start everything; `down` — stop and remove it.
- Services, the **network** compose creates (`app` reaches `web` at `http://web` — by service name), `depends_on`, `logs`, `exec`.
- **The payoff:** open one of the `docker-compose.yml` files from the course examples repo and read it together — *you now understand every line.* This is what `docker compose up` runs from the architecture sessions onward.

##### Part 4 — Where does this actually run? Cloud computing (30 min) — blackboard + discussion
Everything so far ran on *a machine you control* — the webtop container in Sessions 2–4, your laptop today. In the real world it runs on a server somewhere — and that "somewhere" is a real architectural and business decision.

- **Two homes for your containers:** your organisation's **own machines (on-prem)**, or rented from a **cloud** provider (AWS, Azure, GCP, …).
- **VM vs container, in one line:** a virtual machine emulates a whole computer; a container shares the host's kernel and ships just your app — lighter, faster to start, which is why cloud platforms love them.
- **Cloud service models** (board): how much the provider runs *for* you —
  - **IaaS** — they give you a bare VM; you install and run everything (your container included).
  - **PaaS** — you push code/containers; they handle the servers, scaling, patching.
  - **SaaS** — you just *use* finished software (Gmail, GitHub) — no infrastructure at all.
- **The reflection — pros & cons, and the business model:** on-prem (big upfront cost/*capex*, full control, fixed capacity, you carry the ops burden) vs cloud (pay-as-you-go/*opex*, elastic scaling, less to manage — but vendor lock-in, ongoing cost, and questions of data location/compliance). There is no universal winner; it depends on the workload and the business.

**Discussion (in groups, then share):** for each scenario, cloud or on-prem — and *why*?
- a two-person startup launching an MVP;
- a hospital storing patient records;
- a shop with huge traffic spikes on Black Friday and quiet weekdays.

> We don't *deploy* to a cloud today (that's the DevOps semester) — today is about being able to **reason** about the choice.

##### Part 5 — The group assignment (10 min)
Walk through the assignment brief below, the rubric, and the deadline.

#### Exercise (in class)

- Write a `Dockerfile` that containerises a small **script** that summarises a file — adapt `report.sh` from Part 2 or write your own Session 3-style pipeline — and run it.
- Write a small `docker-compose.yml` with **two services** and `docker compose up` it.
- Commit both to your repo and **push**.

#### Mandatory Group Assignment — "Containerised Toolbox"

**Type**: Group  
**Hand in**: 18/9 (ItsLearning)  
**Hard deadline**: 3 days before the exam  
**Mandatory**: this assignment must be approved before you can attend the semester exam

Build a small, runnable `docker compose` project: a shell script your group wrote, packaged in a container, that **talks to a web service running alongside it**.

**Requirements**

1. A **shell script your group wrote** that **uses a web service over the network** — and does something genuinely useful. Pick a shape:
   - a **checker** — every few seconds, `curl` the service, record the **status code and response time**, and flag when it's down or slow;
   - a **poller** — `curl` an endpoint that returns data (JSON or text), pull out the field(s) you care about with pipes, and append them to a growing log with a timestamp;
   - a **feeder** — turn some input into a file the service serves, then re-check it's served correctly.

   Session 3 skills are enough (`curl`, HTTP status codes, pipes, `grep`/`cut`/`sort`, exit codes, redirection); a `while … sleep` loop is fine — look it up. It must **handle failure gracefully** — the service not up yet, a timeout, a non-200 response (this is the Session 4 "the network is unreliable" lesson, in code). **Not** a copy of Part 2's `report.sh` — your script has to *talk to the service*.
2. A **`Dockerfile`** that packages the script into an image, with a `RUN` step that installs what it needs (e.g. `curl`, `jq`).
3. A **`docker-compose.yml`** with **two services that work together** — your script's container plus the web service it talks to. The web service can be as simple as `python3 -m http.server`. Or you can use stock images like `nginx:alpine`. They must reach each other **by service name** (e.g. `curl http://web/`).
4. The whole thing in a **Git repo on GitHub**, with a **`README.md`** that explains: what it does, how to run it (`docker compose up`), and what each file/service is responsible for.

> Optional stretch — **only if your group already knows SQL**: swap the web service for a **Postgres** container and have your script write rows into it with `psql`.

**Hand-in**

- A link to your group's **GitHub repository**, submitted via **ItsLearning** by **18/9**.
- One submission per group; list all members in the README.

**Assessment (pass / needs-rework)** — you pass when:

- [ ] `docker compose up --build` runs the project without manual fixing.
- [ ] The script runs **inside a container** and **actually calls the web service** (`curl`s it, reads its responses) — not two containers that ignore each other.
- [ ] The script **survives the service being slow or not-yet-up** (it retries or logs the failure — it doesn't just crash).
- [ ] The two services reach each other **by service name** (not a hard-coded IP).
- [ ] The README lets a stranger clone and run it, and explains each part.
- [ ] Everything is committed to Git with a sensible history (not one giant commit at the end).

#### After Class

- In your groups create the shared GitHub repo today.
- Sketch what your toolbox will do before you start building — pick which web service it hits and what it does with the responses.
- One paragraph for yourself: for the toolbox you're about to build, would you run it on-prem or in the cloud — and which service model (IaaS/PaaS/SaaS) — and why?

#### Optional

- [optional] The official *Docker get-started* guide — `https://docs.docker.com/get-started/`.
- [optional] AWS's plain-language *Types of Cloud Computing* (IaaS/PaaS/SaaS) — skim for the model definitions.
- [optional] *Docker Compose* docs — the `compose-file` reference, for when you want an option you haven't met.

#### Sub-folder Summary: `05._docker_compose/session-05/`

- **Files:**
  - `report.sh` (23 lines): Executable Bash log summariser accepting an optional filename argument (`log="${1:-sample.log}"`). Uses strict shell safety (`set -euo pipefail`), validates that the file exists and is non-empty (`[[ ! -s "$log" ]]`), writes errors to `stderr` (`>&2`) and exits with code `1` on failure. Reuses Session 3 pipeline primitives to print: total request count (`wc -l < "$log" | tr -d ' '`), total `4xx`/`5xx` error count (`grep -Ec ' (4|5)[0-9][0-9]$' "$log" || true` — note `|| true` prevents `set -e` from aborting when zero errors exist), and top 5 client IPs (`cut -d' ' -f1 "$log" | sort | uniq -c | sort -rn | head -5`).
  - `sample.log` (50 lines): Compact web access log using the same format as Session 3 (`50` total requests, `10` `4xx`/`5xx` errors including `400`, `401`, `403`, `404`, `429`, `500`, `502`, `503`), giving fast, verifiable output when testing the `Dockerfile` and volume mounts.
- **What we learned working with these files:** Packaging an existing CLI tool into a reproducible container image (`FROM`, `WORKDIR`, `COPY`, `RUN chmod +x`, `CMD`), passing runtime data via volumes without rebuilding the image, writing resilient bash (`set -euo pipefail`, `stderr`, exit codes), and understanding how Docker Compose creates an internal DNS network so containers talk to each other by service name.

---

## Part II — Software Architecture Foundations & Layered Architecture (Sessions 06–09)

### Session 06: Intro to Software Architecture

*Source: `06._intro_to_software_architecture/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours**

> What is software architecture, really? Not the diagrams — the underlying thing the diagrams are trying to show. Today you point the agent you set up in Session 1 at a real codebase you've never seen, and learn to see the architecture in it. The codebase is `mistral-vibe-ek-ita`. The tool is Mistral Vibe itself. You don't need to know Python.

#### Learning Goals

- Answer "where is the architecture in this system?" with something more useful than "the diagram."
- Recognise architecture as **decisions, boundaries, and conventions**.
- Distinguish architecture from implementation choices that look architectural but aren't.
- Build vocabulary for the rest of the semester: *component*, *boundary*, *contract*, *convention*.
- Use a coding agent (Mistral Vibe) to investigate an unfamiliar codebase — and verify what it tells you.

#### Before Class

- Bring a laptop with `git` installed and a terminal you're comfortable with.
- Confirm **Mistral Vibe still works** — open a terminal and run `vibe` (installed back in Session 1). If it launches, you're set; if not, fix it *before* class, not during.
- Confirm **Docker still works** (from Session 5) — `docker ps` should run without error.
- Bring a system **you** have built or worked on (any language, any size). Be ready to describe it in 2 minutes.
- [optional] Think for one minute about what "architecture" means to you in software. One sentence. Bring it.

#### Today's Teachings

##### Part 0 — Warm-up: MySQL, but containerised (15 min)
A quick Docker callback before today's main topic. You already know MySQL — probably through MySQL Workbench. Today you run the exact same database, but **in a container** instead of installed on your machine, and connect to it from a **VS Code extension** instead of a separate app.

**Run MySQL in a container** ([Docker Hub: `mysql`](https://hub.docker.com/_/mysql)):

```bash
docker run --name some-mysql -e MYSQL_ROOT_PASSWORD=my-secret-pw -p 3306:3306 -d mysql:8.0
```

The `-p 3306:3306` is what makes this reachable from *outside* the container — same port mapping idea from Session 5, now put to use with a database instead of a web server. Confirm it's up: `docker ps`.

Same thing, as a `docker-compose.yml` (same parameters, Session 5 shape):

```yaml
services:
  some-mysql:
    container_name: some-mysql
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: my-secret-pw
    ports:
      - "3306:3306"
```

`docker compose up -d` instead of the `docker run` line above — same container, same result.

**Connect from VS Code** instead of MySQL Workbench: install the **Database Client** extension ([database-client.com](https://database-client.com)) — search "Database Client" in the VS Code marketplace — then add a MySQL connection with the same details you'd type into Workbench:

- Host: `localhost` (or `127.0.0.1`)
- Port: `3306`
- User: `root`
- Password: `my-secret-pw`

Run `SHOW DATABASES;` to confirm the connection works.

The point: same MySQL, same SQL, same credentials — just running **isolated in a container** and reached through a **different client**. Nothing about the database itself changed; where and how it runs did. Keep that distinction in mind — it's the same kind of question today's session asks about *architecture*: which parts of a system are load-bearing, and which are just the tool you happened to use to reach it?

##### Part 1 — Three definitions, side by side (20 min)
Three useful framings of architecture, all true, all slightly different:

- "Architecture is the parts that are hardest to change."
- "Architecture is the decisions you wish you'd made earlier."
- "Architecture is whatever the next developer needs to know."

Map each onto your bring-your-own system. Which fits best? Why? The three frames feel different but they're compatible — we won't pick a winner.

##### Part 2 — Meet the codebase (10 min)
You installed Mistral Vibe back in Session 1 — today you point it at something real. You point it at its own source code.

**A. Clone the repo (the thing we study).**

```bash
git clone https://github.com/Ek-Ita-Swa-Iti/mistral-vibe-ek-ita.git
```

You'll come back to this every week. Don't delete it.

**B. Point Vibe at it.** Launch Vibe from inside the clone:

```bash
cd mistral-vibe-ek-ita
vibe
```

**Sanity check.** Ask Vibe: *"what is this repo?"*. If you get a sensible answer, you're set.

> We are not going to *develop* Vibe or write Python. We're going to use Vibe to *study* Vibe. If anything in your setup misbehaves, raise your hand — we'll fix it together rather than skip ahead.

A few things worth knowing about the Vibe interface (we'll use them later):

- `@` references a file with autocompletion.
- `!` prefix runs a shell command directly.
- `/help` lists everything else.

> **If Vibe is hanging or feels slow:** run `vibe --setup` and choose to log in through your browser.

##### Part 3 — Where is the architecture? (30 min)
With Vibe set up, look at the cloned repo in your file browser — *no source files open yet*. Just folder names, file names, and what's at the top level. Together as a class:

- What can we already say about this system without reading a single line of Python?
- What do `cli/`, `acp/`, `core/` suggest?
- What does the presence of `tests/`, `.github/workflows/`, `pyinstaller/`, `flake.nix` tell us?

The point: structure carries most of the architectural signal. You don't need to read the code to see the shape.

##### Part 4 — Ask Vibe, then check (30 min)
Now turn to your agent. Run these three prompts in order. For each, *open at least one file Vibe names* and check whether the claim holds up, then ask follow up questions:

1. *"Give me a one-paragraph description of what this repo is and what its top-level structure suggests about its architecture."*
2. *"What are the three or four most architecturally important files in this repo? For each, explain in one sentence why."*
3. *"Identify one boundary in this codebase — somewhere two parts have agreed on a contract. Name the boundary, the contract, and the two parts."*

You're not reading the Python. You're checking whether the named file exists, whether the claim about it is *visible* from filenames, comments, and imports. Did Vibe oversell? Did it land?

This is the smallest version of what we'll do every week: **ask, verify, refine**.

##### Part 5 — Architecture vs implementation (25 min)
Not every decision in a codebase is architectural — most are just *a* reasonable choice among several that would have worked fine. Architecture is the subset that's expensive to undo, or that everything else quietly ends up depending on. Reuse Part 1's framings to tell them apart: **would this be painful to change later? Is it a decision you'd want made early, before other things get built on top of it?**

Vote first (show of hands) on each one — architecture, or implementation? — then discuss why:

- Vibe's choice of programming language (Python).
- Vibe has separate `cli/` and `acp/` entrypoints.
- Vibe is packaged via PyInstaller, uv, *and* a Nix flake.
- The LLM-backend folder is named `backend` instead of `provider` or `vendor`.

##### Part 6 — Pair exercise: find a component, a boundary, a convention (25 min)
In pairs, use Vibe to investigate the repo. Find one of each:

- **One component** — a part of Vibe that does one identifiable thing. (Give a file or folder path.)
- **One boundary** — a place where two parts of the system meet. (What's on each side?)
- **One convention** — a rule the codebase follows consistently. (Give two or three examples that follow the rule.)

These are the three pieces of architecture-vocabulary we introduced today. Use only those — don't reach for "layered" or "hexagonal" yet; those come later in the semester.

Write a 5-line summary per pair (paper or markdown). Drop it in your semester notebook.

##### Part 7 — Synthesis (20 min)
Each pair shares what they found. The class assembles a shared map of "things we noticed in Vibe today." We'll come back to this map all semester.

**We will return to this repo every week. You will get to know it. By session 21, you will be able to read its architecture out loud — without speaking Python.**

#### Exercise

Write half a page on your bring-your-own system using today's vocabulary:

- One or more **components**.
- One or more **boundaries**.
- One or more **conventions**.
- One decision you'd revisit — what you'd change.

Drop it in your semester notebook.

#### Investigation (after class)

The pattern: ask Vibe a real question, verify against the codebase, write up what you learned. We'll do a version of this every week. Pick **two** of the three:

##### Prompt 1 — Vibe's reading of itself
> "Describe the architecture of this repo in 5–7 bullet points. For each bullet, point to the file or folder that justifies the claim."

**Verify:** open at least two of the named paths. Does each justify the claim made about it? Note one bullet that holds up perfectly and one that's hand-wavy.

##### Prompt 2 — Hidden conventions
> "What conventions does this repo follow that aren't written down anywhere? Look at folder structure, file naming, and how related files are grouped."

**Verify:** spot-check by listing the contents of two folders Vibe calls out. Does the convention actually hold? Find one place the convention is *broken* — if it always holds, the agent over-generalised.

##### Prompt 3 — The hardest-to-change parts
> "Which parts of this codebase do you think would be most disruptive to change? Rank the top three and explain why."

**Verify:** for the top-ranked answer, search the repo for how many files reference it (Vibe can run this for you). Does the count match the reasoning?

##### Deliverable
Half a page in your semester notebook (markdown is fine):
- **What I investigated** — which two prompts.
- **One claim Vibe got right** — and how you know.
- **One claim that was vague, wrong, or oversold** — and how you checked.
- **What changed in my understanding of architecture** — one or two sentences.

Bring it to session 7. We'll spend the first 10 minutes comparing notes.

#### After Class

- Set up your semester notebook (digital or paper). One section per session.
- Skim ahead: session 7 covers *quality attributes* — what "good" means when you can't say "it works."

---

### Session 07: Quality Attributes

*Source: `07._quality_attributes/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours**

> Last session we learned to point at the architecture. This session we ask the next question: when the system works, what makes it *good*? Fast? Safe? Cheap to change? These are the **quality attributes** — and they fight each other. Today we learn to name them, point at them in Vibe, and write requirements precise enough to actually verify.

#### Learning Goals

- Name the quality attributes the course will use: performance, scalability, availability, security, maintainability, cost.
- Spot each of them in `mistral-vibe-ek-ita` without reading method bodies.
- Recognise quality-attribute trade-offs and articulate one in your own words.
- Turn a vague wish ("it should be fast") into a **quality-attribute scenario** — source, stimulus, environment, artefact, response, measure.
- Write three scenarios for Vibe using only this session's and last session's vocabulary.

#### Before Class

- Have your `mistral-vibe-ek-ita` clone and `vibe` working from last session.
- Bring the system you described in S6.
- [optional] One sentence: the most annoying non-functional problem in a system you've used recently.

#### Today's Teachings

##### Part 0 — Recap: Session 6 (5 min)
Last session's goals:

- Answer "where is the architecture in this system?" with more than "the diagram."
- See architecture as **decisions, boundaries, and conventions**.
- Tell architecture apart from implementation choices that only look architectural.
- Build vocabulary: **component**, **boundary**, **contract**, **convention**.
- Use a coding agent (Vibe) to investigate an unfamiliar codebase, verifying every claim it makes rather than taking it on faith.

Today builds on that vocabulary with a new lens: not just *what* the system is made of, **but how well it does what it does**.

##### Part 1 — What does "good" mean? (15 min)
Imagine Vibe ships with no bugs. Every feature works exactly as specified. Could it still be a bad product?

The answers — *slow, leaks the API key, only works on my laptop, impossible to extend* — are all real. None of them are about whether the code "works". They're about **quality attributes**: properties of the system that aren't "what it does" but "how well it does it".

The six we look at this semester:

- **Performance** — how fast?
- **Scalability** — does it cope as load grows?
- **Availability** — when you need it, is it there?
- **Security** — confidentiality, integrity, availability of data.
- **Maintainability** — how cheaply can change happen?
- **Cost** — sometimes the deciding constraint.

##### Part 2 — The big six, anchored to Vibe (40 min)
For each QA, we'll define it and then *point* — to a folder, a file, a behaviour in Vibe.

- **Performance.** Type `vibe`. How long does it take to be ready? That's a latency you can measure.
- **Scalability.** Vibe is a single-user CLI. Be honest: scalability isn't its biggest worry. (That's a useful realisation — not every QA matters for every system.)
- **Availability.** What happens when the Mistral API is down? Does Vibe crash, retry, fail gracefully?
- **Security.** Your API key lives in the OS keychain (macOS Keychain, Windows Credential Manager, Linux Secret Service) — not a plaintext file (confidentiality). The `!` shell-command shortcut means the agent can execute things on your machine (integrity, trust boundary). The agent reads files you point it at — what if a file contains a prompt injection?
- **Maintainability.** `tests/` exists. The `backend/` folder isolates one LLM vendor from another. Adding a new vendor shouldn't require touching the rest. Verify by looking at the folder.
- **Cost.** Every prompt is API tokens. You'll feel this directly this semester.

The six are not a checklist. They're **lenses** — the same system, read six different ways.

##### Part 3 — Trade-offs are mandatory (35 min)
Quality attributes fight each other. Vote first, discuss after:

- **Performance vs maintainability.** Vibe could cache aggressively to start instantly — at the cost of more code paths and staler results. Worth it?
- **Security vs performance.** Every prompt could be scanned for injection. Cost: latency. Worth it?
- **Portability vs cost-of-build.** PyInstaller + uv + Nix triples the packaging work. Worth it?
- **Maintainability vs delivery speed.** Tests slow the first ship. Worth it?

The lesson: there is no architecture without trade-offs. Anyone telling you a design is fast *and* cheap *and* easy to change is selling you something else.

A sharper way to put last session's framing: **a decision is architectural when it commits the system to a trade-off it can't easily reverse**.

##### Part 4 — From wish to scenario (35 min)
"It should be fast" is not a requirement. It's a wish. Architects turn wishes into something testable.

The shape:

> **source** → **stimulus** → **environment** → **artefact** → **response** → **response measure**

Worked example — we build this together on the board:

- Wish: *Vibe should feel fast.*
- Scenario: *A user (source) types* `vibe` *in their terminal (stimulus), on a 2-year-old laptop with a warm cache (environment). The CLI binary (artefact) launches and reaches the prompt-ready state (response) in under 1.5 seconds (response measure).*

Each slot removes ambiguity. The measure makes it falsifiable. The environment kills "well, on my machine…" arguments.

Quick exercise: turn "Vibe should be secure" into one scenario. Three pairs read theirs out. If the measure isn't measurable, we sharpen it together.

##### Part 5 — Pair workshop: scenarios for Vibe (30 min)
In pairs, write **three** scenarios for Vibe:

1. One for **performance**.
2. One for **security**.
3. One for an attribute of your choice — availability, maintainability, cost, portability.

Rules:

- Use all six slots: source, stimulus, environment, artefact, response, measure.
- Each measure must be a number, a yes/no, or a named threshold. "Fast" doesn't count. "Under 200 ms p95" does.
- Each scenario should be specific enough that you could imagine writing a test for it.

Vocabulary: today's (the six QAs, *scenario*, *trade-off*) plus last session's (*component*, *boundary*, *contract*, *convention*). Not yet: layered, hexagonal, microservices — those land in the next sessions.

##### Part 6 — Synthesis (15 min)
Each pair reads their hardest scenario. As a class we ask: is the measure measurable? Is the environment specified? Would two engineers agree on the outcome?

From here on, every architectural style we look at — layered, hexagonal, microservices, event-driven — gets the same question: **which quality attributes does it buy you, and what does it cost?**

#### Exercise

Half a page in your semester notebook:

- Pick three quality attributes that matter most for your bring-your-own system.
- Write one scenario per attribute, in the six-slot shape.
- One sentence: which two of these attributes most clearly trade off against each other, and why.

#### Investigation (after class)

Same pattern as last session: ask Vibe, verify against the repo, write up what you learned. Pick **two** of the three:

##### Prompt 1 — Which QAs does Vibe optimise for?
> "Looking at this repo, which two or three quality attributes do you think the maintainers care about most? Point to specific files, folders, or patterns that justify each claim."

**Verify:** open at least one path Vibe cites for each claim. Does the file actually evidence the attribute, or did the agent reach? Note one claim that holds up and one that's hand-wavy.

##### Prompt 2 — Find a quality-attribute trade-off
> "Find one place in this codebase where two quality attributes are in tension with each other. Explain which two, and how the current design resolves the tension."

**Verify:** name the file or folder the trade-off lives in. Can you state the trade-off in your own words without the agent's phrasing? If not, it didn't land — re-ask.

##### Prompt 3 — Write a scenario, then critique it
Pick one of: CLI startup latency; Behaviour when the Mistral API returns a 5xx; Security of the `!` shell-command feature.

Ask Vibe:
> "Write a quality-attribute scenario for [your topic] in the source → stimulus → environment → artefact → response → measure shape. Then critique your own scenario: what's vague, what's not measurable, what assumption could be wrong?"

**Verify:** does the response actually use all six slots? Is the measure a number or a yes/no? Rewrite the weakest slot yourself.

##### Deliverable
Half a page in your semester notebook:
- **What I investigated** — which two prompts.
- **One claim Vibe got right** — and the file or measure that justifies it.
- **One claim that was vague, wrong, or oversold** — and how you sharpened it.
- **One quality-attribute trade-off I now see in Vibe** — one or two sentences.

Bring it to session 8. First 10 minutes we'll compare.

#### After Class

- Skim ahead: session 8 covers **layered architecture** — the oldest mainstream style. We'll ask which of today's quality attributes it actually buys you.

#### Optional

- [optional] Bass, Clements, Kazman — *Software Architecture in Practice*, chapter 4 (Quality Attributes). The canonical source for the scenario shape we used today.
- [optional] OWASP Top 10 (web edition) — useful background for the security examples; we revisit in session 20.

---

### Session 08: Layered Architecture

*Source: `08._layered_architecture/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours**

> The oldest architectural style still in everyday use. Layers are easy to draw, easier to misuse. Today we ask: what makes a stack actually layered? Is Vibe layered? And how do you spot a layered architecture that has quietly become spaghetti? After class, you'll change a real system's persistence layer and test how layered it actually is.

#### Learning Goals

- Define a **layer** and the **dependency-direction** rule that makes a stack "properly" layered.
- Recognise the canonical web layers (presentation, application, domain, persistence).
- Judge whether a real codebase is layered — including Vibe — by looking at *dependencies*, not folders.
- Name the quality attributes layered buys you and the ones it costs.

#### Before Class

- Pick an open-source project on GitHub you can read, written in a language you know. Have it cloned (or at least bookmarked) and skim its top-level folders before class. Examples: Spring PetClinic, a Django app, an Express API, a Ktor backend, a Nest service — anything with visible structure.
- [optional] One sentence: a codebase where you've felt "the layers exist but everything touches everything anyway".

#### Today's Teachings

##### Part 1 — What "layered" means (25 min)

In class we'll walk through a tiny example: a textbook 4-layer notes service. Two versions, same shape:

- `example-kotlin/` — Ktor + Postgres
- `example-python/` — FastAPI + Postgres

(The folder also includes a stripped-down 2-layer `example-node/`.) Both 4-layer examples run with one command: `docker compose up --build` from inside the folder. Pick whichever language you're more comfortable in.

A **layer** is a horizontal slice of the system. The classic web stack has four:

- **presentation** — receives requests, renders responses
- **application** — orchestrates use cases, coordinates the layers below
- **domain** — business rules and the model of the world
- **persistence** — talks to the database, files, external systems

###### The dependency rule

> The rule that *makes* this stack layered: **dependencies point downward only**.
>
> - A layer may call the layer below.
> - A layer **may not** call a layer above.
> - Ideally, a layer doesn't reach sideways either.

**Dependency, not data.** The arrows mean *imports*, not *data flow* — return values travelling back up are normal. What's forbidden is persistence's code importing from application or presentation.

```mermaid
flowchart TB
    PRES[presentation] -->|"may depend on"| APP[application]
    APP -->|"may depend on"| DOM[domain]
    DOM -->|"may depend on"| PERSIST[persistence]
    PERSIST -.->|"✗ import — forbidden"| APP
```

Two flavours: **strict** (each layer calls only the next layer down) and **relaxed** (a layer can reach any layer below). Most real systems are relaxed.

```mermaid
flowchart TB
    subgraph Strict["strict — only the layer directly below"]
        direction TB
        P1[presentation] -->|"depends on"| A1[application]
        A1 -->|"depends on"| D1[domain]
        D1 -->|"depends on"| PS1[persistence]
    end
    subgraph Relaxed["relaxed — any layer below"]
        direction TB
        P2[presentation] -->|"depends on"| A2[application]
        A2 -->|"depends on"| D2[domain]
        D2 -->|"depends on"| PS2[persistence]
        P2 -.->|"depends on"| D2
        A2 -.->|"depends on"| PS2
    end
```

Note how this connects to last week's vocabulary:
- The boxes are **components** (S6).
- The horizontal lines are **boundaries** (S6).
- "Arrows point down" is a **convention** the system commits to (S6).
- "I can swap one layer without touching the others" is a **maintainability** claim (S7).

##### Part 2 — Is Vibe layered? (35 min)
Open question, investigated together. Use the file browser and Vibe.

First, the top-level. `vibe/` contains:
- `cli/` — the interactive terminal interface
- `core/` — the agent, LLM clients, tools, prompts, telemetry
- `acp/` — an alternative entrypoint
- `setup/` — install/setup helpers

Looks layered: `cli/` is presentation, `core/` is application + domain. The dependency rule should say *`cli/` imports from `core/` and not the other way around*.

Ask Vibe: *"List every import where `cli/` references something in `core/`, and every import where `core/` references something in `cli/`. Tell me the direction the dependency flows."*

Verify on at least one file. If the arrows go one way only, the outer shape is layered. If they go both ways, it isn't.

Now zoom into `core/`. Look at its contents:
- `llm/` with a `backend/` folder containing one file per vendor (anthropic, mistral, vertex, generic, …)
- `agents/`, `session/`, `tools/`, `prompts/`, `skills/`
- cross-cutting: `logger.py`, `tracing.py`, `telemetry/`, `middleware.py`

Is *this* layered? Probably not the way the canonical four-layer stack is. It's organised by capability, not by horizontal slice. The `llm/backend/` folder, in particular, looks like something else entirely. (We'll name that something else next week.)

So what's the verdict? The grep is more interesting than "yes" or "no". `cli/` leans on `core/`, as a presentation-over-application stack should — but you'll also find a few imports running *upward*, from `core/` back into `cli/`. That's an **upward dependency**, exactly what the arrows-down rule forbids (named in Part 3). So: **Vibe's outer shape *looks* layered but leaks at the edges, and its `core/` is something else entirely on the inside.** Hold both halves of that thought — they're the bridge to hexagonal architecture in Session 9a.

##### Part 3 — Why it works when it works (25 min)
Layered's pay-offs, in QA terms:

- **Maintainability.** Swap Postgres for MySQL by replacing the persistence layer. Swap the HTML framework by replacing the presentation layer. *In theory* — reality is messier, but the theory is the goal.
- **Testability.** Each layer can be tested in isolation by stubbing the layer below. Vibe's `tests/` is layer-respecting in places.
- **Onboarding cost.** A new developer can read one layer at a time. That's a real cost benefit.
- The arrows-down rule is a *load-bearing convention*: small enough to fit on a sticker, big enough to shape months of design discipline.

##### Part 4 — How it falls apart (35 min)
Three classic failure modes. For each, find an example — in [Vibe](https://github.com/Ek-Ita-Swa-Iti/mistral-vibe-ek-ita), or in your bring-your-own codebase.

- **The shortcut.** A presentation file imports directly from persistence, skipping the layers in between. *In Vibe:* would `cli/` ever import from `core/llm/backend/` directly? Ask Vibe to look.
- **The God-domain.** Business logic ends up in controllers because the domain layer is empty. *Diagnostic:* a controller file over 400 lines.
- **The anaemic stack.** Layers exist as folders, but every change touches all of them. *Diagnostic:* pick a recent commit; how many layers did it modify?

The lesson: **layered is a discipline, not a folder structure.** A `domain/` folder doesn't make you layered. The dependency rule does.

Ask Vibe: *"Find one place in this codebase where a layering violation either exists or would be tempting. Show me the file and explain the temptation."* Verify by opening the file.

##### Part 5 — Read a real one: bring-your-own (40 min)
In pairs, using the codebase one of you brought:
- What are the layers in your system?
- Are the dependency rules respected? Use your agent to find imports that cross layers in the wrong direction.
- Find one violation. (If you can't find one, find one place a violation would be tempting.)
- What one concrete suggestion would you make as a new joiner tomorrow?

Write a 5-line dossier per pair. Drop it in your semester notebook.

##### Part 6 — Synthesis (10 min)
One pair shares. We end with the bridge to next week: **Vibe's `core/` isn't layered.** It's structured around adapters over multiple LLM vendors — Mistral, Anthropic, Vertex, generic, more. That shape has its own name — ports and adapters — and Session 9a is where we learn it.

#### Exercise

Take the bring-your-own codebase. On paper or in a diagram tool:
- Draw its layers.
- Mark every place a layer is broken with a red dot.
- One sentence per red dot: why is it there?
- One sentence at the bottom: which QA is the breakage costing you?

Bring it to session 9.

#### Investigation (after class)

Same pattern as before: ask, verify, write up. Pick **two** of the four:

1. **Prompt 1 — The dependency direction across cli ↔ core:** List every import where `cli/` references `core/` and vice versa; open two files to verify.
2. **Prompt 2 — Is `core/` layered?:** Judge `core/`'s internal structure; verify two top-level items in `core/`.
3. **Prompt 3 — A layering violation in your bring-your-own:** Identify layers and a suspected violation; open the file to verify.
4. **Prompt 4 — Swap your exam project's database to MySQL:** Predict every file/layer touched before migrating a 2nd-semester project to MySQL (reusing S6's containerised MySQL), perform the change, and compare before vs after to test the maintainability claim ("swap the database, nothing else changes").

**Deliverable:** Half a page in your semester notebook (what you investigated, one claim the agent got right + proof, one vague/wrong claim + check, one QA layered buys and one it costs).

#### After Class & Optional

- Run `example-kotlin` or `example-python` (`docker compose up --build`) and inspect imports directly via `grep -rh "^import com.example.notes" src/main/kotlin` or `grep -rh "^from \.\." notes`.
- [optional] Fowler, M. — *Patterns of Enterprise Application Architecture*.
- [optional] Search BYO repos for "clean architecture" (a layered cousin).

---

#### Sub-repo Summaries for Session 08

Session 08 ships **three runnable sub-repos** implementing the same tiny `notes` service so students see that **architecture is shape/dependency direction, not language or framework**:

##### 1. `08._layered_architecture/example-kotlin/` (Textbook 4-Layer Ktor + PostgreSQL)

- **Purpose & Learning Objective:** Canonical, textbook 4-layer web service in Kotlin used to demonstrate layers, boundaries, downward-only imports, and a composition root before critiquing `mistral-vibe-ek-ita`.
- **Stack & Docker Setup:**
  - Kotlin 2.0.21 (JVM 21), Ktor 2.3.12 (Netty + ContentNegotiation + `kotlinx.serialization` JSON), PostgreSQL JDBC + HikariCP (pool max size 5), Logback.
  - Multi-stage `Dockerfile` (`gradle:8.10-jdk21` builds `installDist` → slim `eclipse-temurin:21-jre` runtime exposing `:8080`). No host Gradle needed.
  - `docker-compose.yml`: `db` (`postgres:16-alpine` with `pg_isready` healthcheck every 2s) + `app` (`depends_on: db: condition: service_healthy`, `DATABASE_URL: jdbc:postgresql://db:5432/notes`, port `8080:8080`).
- **Structure & Exact Layer Dependencies:**
  - `web/Routes.kt` (Presentation) → imports `application.NoteService`, `domain.InvalidNoteException`. Exposes `GET /`, `GET /notes`, `GET /notes/{id}` (`400` non-numeric / `404` missing), `POST /notes` (`201` created / `400` invalid). Defines `CreateNoteRequest` and `ServiceInfo`.
  - `application/NoteService.kt` (Application) → imports `domain.Note`, `domain.NoteRules`, `persistence.NoteRepository`. Orchestrates `list()`, `get(id)`, and `create(title, body)` (calls `NoteRules.validateTitle(title)` then `repo.insert(...)`).
  - `domain/Note.kt` (Domain) → imports **nothing from the project** (only `kotlinx.serialization.Serializable`). Defines `Note(id, title, body)`, `InvalidNoteException`, and `NoteRules.validateTitle` (trims, rejects blank or >100 chars).
  - `persistence/NoteRepository.kt` (Persistence) → imports `domain.Note`. Raw JDBC prepared statements (`findAll`, `findById`, `insert ... RETURNING id`) + `initSchema` (`CREATE TABLE IF NOT EXISTS notes`).
  - `Main.kt` (Composition Root) → wires `dataSource → initSchema → NoteRepository → NoteService → noteRoutes` inside Ktor Netty on `0.0.0.0:8080`.
- **Verification Command:** `grep -rh "^import com.example.notes" src/main/kotlin` proves zero upward imports and zero `web → persistence` shortcuts.
- **What We Learned / Deliberate Omissions:**
  - If `web/Routes.kt` bypassed `NoteService` to call `NoteRepository` directly (the **shortcut** failure mode), `NoteRules.validateTitle` would be bypassed.
  - **Deliberately no repository interface:** `application/` imports the concrete `NoteRepository` directly — that is classic layered architecture (contrasted later with Hexagonal / Dependency Inversion where the core owns the interface).
  - **Compromise noted in class:** Kotlin's domain `Note` carries `@Serializable` and is returned directly over the wire (no separate response DTO).

##### 2. `08._layered_architecture/example-python/` (Textbook 4-Layer FastAPI + PostgreSQL)

- **Purpose & Learning Objective:** Functionally identical sibling to `example-kotlin/` proving that **layering is about dependency direction, not language or framework**.
- **Stack & Docker Setup:**
  - Python 3.12-slim, FastAPI `0.115.4`, Uvicorn, `psycopg[binary]` + `psycopg-pool` (raw SQL, no ORM, synchronous route handlers to stay focused on layering). Ships interactive OpenAPI docs at `http://localhost:8080/docs`.
  - `docker-compose.yml`: Identical `postgres:16-alpine` + `pg_isready` healthcheck + `app` on `:8080`.
- **Structure & Exact Layer Dependencies:**
  - `notes/web/routes.py` → imports `application.service.NoteService`, `domain.note.InvalidNoteError`. Defines its own Pydantic wire models (`CreateNoteRequest`, `NoteResponse`, `ServiceInfo`), cleanly separating HTTP wire DTOs from the domain model.
  - `notes/application/service.py` → imports `domain.note` (`Note`, `validate_title`) and concrete `persistence.repository.NoteRepository`.
  - `notes/domain/note.py` → **stdlib only** (`@dataclass(frozen=True) class Note`, `InvalidNoteError`, `validate_title`). Completely framework- and DB-agnostic.
  - `notes/persistence/repository.py` → imports `domain.note.Note`. Raw parameterized SQL via `psycopg_pool.ConnectionPool` (`%s` placeholders, `RETURNING id`, `init_schema`).
  - `notes/main.py` → Composition root (`create_app()` wiring pool → schema → repo → service → FastAPI router).
- **Verification Command:** `grep -rh "^from \.\." notes` confirms strict downward dependencies.
- **What We Learned (Kotlin vs Python Subtlety):** Python's `domain/note.py` achieves zero framework coupling (no `@Serializable` annotation needed because `web/routes.py` maps to `NoteResponse`), demonstrating tighter layer isolation than the Kotlin version while sharing the exact same architectural shape.

##### 3. `08._layered_architecture/example-node/` (Minimal 2-Layer Backend + Separate Frontend)

- **Purpose & Learning Objective:** Stripped down to the **absolute minimum** where the dependency-direction rule is still meaningful: **2 layers only** (`presentation/` and `persistence/`, no application or domain), **zero npm dependencies** (Node built-in `http`), and **two separate Docker images** (`backend:3000` and `frontend:8080`).
- **Structure & Implementation:**
  - `docker-compose.yml`: Two services (`backend` on `3000:3000`, `frontend` on `8080:8080`, `depends_on: backend`). No database yet.
  - `backend/src/presentation/server.js`: Raw Node `http.createServer` handling `GET /notes`, `POST /notes` (validates JSON + required `title`/`body`), `GET /notes/:id` (regex `^/notes/(\d+)$`). Explicitly sets `Access-Control-Allow-Origin: *` because frontend (`:8080`) and backend (`:3000`) are different browser origins. Imports `../persistence/notesRepository` — the **only** cross-layer `require(` in the project (`grep -rn "require(" backend/src`).
  - `backend/src/persistence/notesRepository.js`: Hardcoded in-memory array (`Welcome`, `Second note`) exposing a synchronous 3-function contract: `findAll()`, `findById(id)`, `create(title, body)`. Marked explicitly as a development stand-in / swap point.
  - `frontend/server.js` + `public/index.html` + `public/app.js`: ~30-line static file server serving vanilla HTML/JS; `app.js` calls `fetch("http://localhost:3000/notes")` and renders an `<li>` list.
- **What We Learned (Crucial Networking Gotcha):**
  - The frontend container **never calls the backend container** — it only serves static files to the user's browser. Because `app.js` executes *inside the browser* (outside the Docker network), it **must** call `http://localhost:3000` (the published host port), **not** `http://backend:3000`. Contrasted directly with server-side container-to-container calls (which *do* use Docker Compose service names like `db`, `mongo`, `ollama`, `qdrant`).

##### Cross-Example Comparison (Session 08)

| Aspect | `example-kotlin` | `example-python` | `example-node` |
|---|---|---|---|
| Layers | 4 (`web`, `application`, `domain`, `persistence`) + `Main.kt` | 4 (`web`, `application`, `domain`, `persistence`) + `main.py` | 2 (`presentation`, `persistence`) + separate `frontend` |
| Stack | Ktor + JDBC/HikariCP + Postgres | FastAPI + psycopg3 + Postgres | Zero-dep Node `http` + in-memory array |
| Wire DTOs vs Domain | Domain `Note` serialized directly | Separate Pydantic `NoteResponse` | Plain JSON objects `{ id, title, body }` |
| Primary Teaching Focus | Textbook 4-layer stack + composition root | Language-agnostic shape + pure stdlib domain | Isolating the 1-line dependency rule + browser vs container networking |

---

### Session 09: Layered Architecture (Hands-on)

*Source: `09._Layered_architecture_hands_on/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours**

> Last week we found the layers and the rule that holds them together. Today we make it concrete: one tiny layered service, and then you swap its persistence layer — twice — and see what the dependency rule buys you.

#### Learning Goals

- Restate the principles of **layered architecture** — layers, the downward dependency rule, and how to verify it from the imports — on the smallest possible working example.
- Swap a persistence layer — to a JSON API and to MongoDB in Docker — by writing a new file and changing a single line in the layer above.

#### Before Class

- Pull the latest course repo and have Docker running — we open with a live demo of `example-node/` in this folder.

#### Today's Teachings

##### Part 1 — Layered architecture, live: the Node.js example (20 min)

We start by looking at code together. I will demo a tiny notes service and use it to walk through the principles of layered architecture from S8 — this time on an example small enough to hold in your head at once.

The example lives right here in this session's folder:

```bash
cd 09._Layered_architecture_hands_on/example-node
docker compose up --build
```

Then open `http://localhost:8080`, or talk to the backend directly with `curl localhost:3000/notes`.

What it is, in one breath: **two layers only** (`presentation/` and `persistence/`), **zero npm dependencies** (Node's built-in `http` module), and a separate backend and frontend Docker image.

Follow along during the demo and keep these questions in mind:

- Where are the layers, and what is each one responsible for?
- Which way do the dependencies point? How would you *prove* it without trusting anyone's diagram?
- What would it take to swap the hardcoded persistence for a real database — and which files should *not* have to change?

The demo ends by answering the last question live: we will swap the hardcoded persistence layer for a new one that reads from a **MySQL** database running in a Docker container. Watch what changes — a new file in `persistence/`, a database service in `docker-compose.yml`, and the one `require(...)` line in `server.js`. Watch what *doesn't* change: the rest of `server.js`, the frontend, and the `curl` commands.

##### Part 2 — Exercise: swap the persistence layer yourself (45 min)

Now you do the same swap, twice. Work in pairs, in your own copy of `example-node/`.

**The rules for both parts:**

- Write a **new file** in `backend/src/persistence/`. Don't edit `notesRepository.js` — the hardcoded version stays as it is.
- The new file must export the same three **async** functions with the same shapes: `findAll()` → array of notes, `findById(id)` → one note or `null`, `create(title, body)` → the created note. Each note looks like `{ id, title, body }`, with a **numeric** `id`.
- In `presentation/server.js` you may change **exactly one line**: the `require(...)` at the top. Nothing else.
- Done means: the three `curl` commands from the example's README work **unchanged**, and the frontend on `http://localhost:8080` still lists notes.

###### Part 2a — Persistence that reads from a JSON API

Create `persistence/notesRepository.api.js` that stores notes in a remote JSON API instead of in memory: **[JSONPlaceholder](https://jsonplaceholder.typicode.com)**, a free fake REST API.

Its `/posts` resource already has the shape we need — every post has `id`, `title` and `body`:

| Our contract          | JSONPlaceholder call                                    |
|-----------------------|---------------------------------------------------------|
| `findAll()`           | `GET https://jsonplaceholder.typicode.com/posts`       |
| `findById(id)`        | `GET https://jsonplaceholder.typicode.com/posts/{id}` — a `404` means `null` |
| `create(title, body)` | `POST https://jsonplaceholder.typicode.com/posts` with `{ "title": ..., "body": ... }` |

Hints:

- Node 20 has `fetch` built in — you still need **zero** npm dependencies.
- Try the API with `curl` first, before you write any code.
- The API only *pretends* to save: a `POST` returns `201` with `id: 101`, but the post is not really stored, so `GET /posts/101` afterwards gives `404`. That's the API's limitation, not a bug in your code.
- The API returns an extra `userId` field. Should your persistence layer pass it on, or strip it? Decide, and be ready to explain why.

###### Part 2b — Persistence that reads from MongoDB in Docker

Create `persistence/notesRepository.mongo.js` that stores notes in a **MongoDB** database running in its own container.

1. Add a `mongo` service to `docker-compose.yml` (the official `mongo` image).
2. Add the official driver to the backend: `npm install mongodb` inside `backend/`. Your backend now has a dependency — so its `Dockerfile` has to copy `package-lock.json` and run `npm install` before copying `src/`.
3. Connect from the backend with the connection string `mongodb://mongo:27017`.

Hints:

- Why `mongo` and not `localhost`? This time the call goes **container to container**, inside the Docker network — so the service name works. Compare with the frontend's `app.js`, which has to use `localhost:3000` because it runs in the browser.
- MongoDB gives every document an `_id` of its own, which isn't a number. The routes in `server.js` only match numeric ids (`/notes/1`), so you have to keep a numeric `id` field yourself — and decide whether `_id` leaks out through your contract.
- `depends_on` only waits for the MongoDB *container* to start, not for the database to accept connections. Does your first request still work? Find out why — the answer is in the driver, not in your code.

**When you're done with both, answer in your pair:** how many lines of `server.js` did you change in total? Which *single* line knows which persistence layer is in use — and which layer does that line live in? Hold on to that answer: it's where the next session (hexagonal architecture) starts.

##### Part 3 — Demo: inserting a layer (15 min)

We now insert a third layer — an **application** layer — between presentation and persistence in `example-node/`, live. It's deliberately thin: `findAll()` and `findById()` only carry data up and down, and `create()` owns one rule of its own.

The finished version lives on a separate branch, so `master` keeps the two-layer example you just worked on:

- Branch: `s9-application-layer` (`09._Layered_architecture_hands_on/example-node`).

Follow along and keep these questions in mind:

- Which files changed, and which `require(...)` line moved?
- After the change, where does the *one line* you edited in Part 2 live now — and does `server.js` still know that persistence exists?
- `create()` now trims whitespace. Why does that rule belong in this new layer, rather than in `server.js` or in `notesRepository.js`?

#### After Class

- If you didn't finish both halves of Part 2, finish them now — Session 9a's wrap-up compares your Part 2 swap with the hexagonal way.
- Skim ahead: next session covers **hexagonal architecture** (ports & adapters) — the answer to the question Part 2 ends with.

---

#### Sub-repo Summary: `09._Layered_architecture_hands_on/example-node/`

- **Purpose & Learning Objective:** Hands-on proof of layered architecture's **maintainability** promise. Evolves Session 8's `example-node` by turning the repository contract **async** and shipping **four complete, swappable persistence implementations** behind the exact same 3-function contract (`findAll()`, `findById(id)`, `create(title, body)`).
- **Critical Upgrade Over S8 — Async Contract From Day One:**
  - Even the in-memory `notesRepository.js` declares `async function findAll/findById/create`, and `server.js` uses `await` on every repository call.
  - **Why this matters architecturally:** Real databases and remote HTTP APIs return Promises. If the initial contract were synchronous, swapping in MySQL/MongoDB/REST would force every caller in `presentation/server.js` to change. Designing an async boundary upfront keeps presentation untouched.
- **Backend Endpoints (port `3000`):**
  - `GET /notes` → `200` array of `{ id, title, body }`
  - `GET /notes/:id` (numeric regex) → `200` note or `404 {"error":"Note not found"}`
  - `POST /notes` (`{"title","body"}`) → `201` created note or `400` (`Invalid JSON body` / `title and body are required`)
  - Anything else → `404 {"error":"Not found"}`
- **Docker Compose Topology (`docker-compose.yml`):**
  - `backend` (`:3000`, `DB_HOST=db`, `DB_PASSWORD=my-secret-pw`, `depends_on: db`)
  - `db` (`mysql:8.0`, `MYSQL_ROOT_PASSWORD=my-secret-pw`)
  - `mongo` (`mongo:7`)
  - `frontend` (`:8080`, `depends_on: backend`; static HTML/JS calling `http://localhost:3000/notes` from the browser)
  - `backend/package.json` adds `mongodb` (`^6.9.0`) and `mysql2` (`^3.11.0`).
- **The Four Swappable Persistence Repositories (`backend/src/persistence/`):**

| File | Backing Store | Key Implementation Details & Architectural Lessons |
|---|---|---|
| `notesRepository.js` | In-memory JS array | Hardcoded seed (`Welcome`, `Second note`) + `nextId++`. Zero I/O, yet `async` to preserve contract compatibility. |
| `notesAPIRepository.js` | Remote REST API (`jsonplaceholder.typicode.com/posts`) | Uses Node 20 built-in `fetch` (zero npm deps). Maps `404` → `null`. Uses `toNote(post)` to **strip `userId`** so external API fields never leak past the persistence boundary. Demonstrates fake-write demo API behavior (`POST` echoes `id: 101` without persisting). |
| `notesDBRepository.js` | MySQL 8 (`mysql2/promise`) | Reads `DB_HOST`/`DB_PORT`/`DB_USER`/`DB_PASSWORD`/`DB_NAME` from env vars (defaults to localhost for host runs; `DB_HOST=db` in Compose). Implements `connectWithRetry(15, 2000)` because Docker's `depends_on` waits only for container start, **not** MySQL readiness. Bootstraps `CREATE DATABASE`, `CREATE TABLE`, and seeds 2 notes via an awaited `ready` promise. |
| `notesMongoDBRepository.js` | MongoDB 7 (`mongodb` driver) | Currently wired into `server.js` line 8 (`require("../persistence/notesMongoDBRepository")`). Connects via `mongodb://mongo:27017` (container-to-container service name). **No manual retry loop needed** because the official MongoDB driver internally queues operations and retries server selection! Maintains an auto-incrementing numeric `id` (`nextId()`), strips MongoDB's non-numeric `_id` via `toNote(doc)`, and passes a fresh object to `insertOne({ id, title, body })` so `insertOne`'s in-place `_id` mutation doesn't leak into the returned contract object. |

- **What We Learned:**
  - Changing the entire storage engine (in-memory → REST API → SQL/MySQL → NoSQL/MongoDB) required changing **only 1 line** (`require(...)`) in `server.js`, with zero changes to routes, HTTP handling, or the frontend.
  - **Boundary hygiene (`toNote`):** Persistence must translate storage-specific artifacts (`userId`, MongoDB `_id`) into the clean contract shape so upstream layers stay decoupled from database quirks.
  - **The remaining coupling (bridge to Application Layer & Hexagonal):** `presentation/server.js` still contains the concrete `require("../persistence/...")` line; inserting `application/notesService.js` (Part 3 / `s9-application-layer`) moves both persistence selection and business rules (like trimming whitespace) out of presentation.

---

## Part III — REST APIs, Contracts, OpenAPI & Mid-Semester Project (Sessions 10–17)

### Session 10: REST API Architecture I — Constraints, Resources, Methods

*Source: `10._rest_api_architecture_1/README.md`*  
**ITA Software Architecture 2026 Fall | 3 hours**

> REST is the dominant style for web APIs, but most "REST APIs" in the wild aren't strictly RESTful — and that's fine. The point isn't purity; it's understanding the constraints REST commits to and what each one buys you. Today we'll learn that by poking at a real one: GitHub's API.

#### Learning Goals

- Model a domain as **resources** and read URL shapes critically.
- Use HTTP methods (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) correctly, and explain *why* each behaves the way it does.
- Explain what each group of status codes means (2xx success, 3xx redirect, 4xx client error, 5xx server error), and choose the right one for a response.
- Recognise the REST constraints (uniform interface, statelessness, cacheability, …) in a real API you've just used.

#### Before Class

Skim this README before we meet.

#### Today's Teachings

##### Part 1 — Set up: `curl` and a GitHub token (15 min)
We'll spend most of the session hitting a real API directly from the terminal. Set these up first:

1. You need `curl`. It's already on macOS and Linux, and in **Git Bash** on Windows. On Windows, use Git Bash for everything in this session, not PowerShell.
2. Create a **GitHub Personal Access Token (classic)** with read-only scopes (`public_repo`, `read:user`). Save it in an env var, e.g. `export GH_TOKEN=...`.
3. Sanity check:
   ```bash
   curl -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/user | grep '"login"'
   ```
   If you see your username, you're set.

If GitHub auth is genuinely blocking you, you can do most of the session unauthed (60 requests/hour). Bring it up early so we can pair you with someone.

##### The REST constraints, in short
REST is not a technology. It is a set of **constraints**: rules for how a client and a server talk to each other. Each rule takes away some freedom, and in return the system gets something useful: it can grow, be cached, and change without breaking its clients.

- **Client–server:** the client and the server are separate and only talk through requests and responses. *Why:* each side can change without the other. *(Illustration `images/client-server.svg`: A client sends a request to the server and gets a response back.)*
- **Stateless:** every request carries everything the server needs; the server remembers nothing between requests. *Why:* any server can answer any request, so it's easy to add more servers. *(Illustration `images/stateless.svg`: Two requests, each carrying the token, answered by two different servers that remember nothing.)*
- **Cacheable:** every response says whether it may be reused, and for how long. *Why:* fewer requests, faster answers. *(Illustration `images/cacheable.svg`: The first response says it may be reused for 60 seconds, so the next time no request is needed.)*
- **Uniform interface:** every API is used the same way: resources with URLs, standard methods, status codes, and links to what comes next. *Why:* one client, like `curl`, works with any REST API. *(Illustration `images/uniform-interface.svg`: One client uses the same rules to talk to GitHub, your own API and any other REST API.)*
- **Layered system:** the client can't tell whether it talks to the real server or to something in between, like a cache. *Why:* caches, load balancers and security can be added without changing the client. *(Illustration `images/layered-system.svg`: The client talks to a cache, which talks to a load balancer, which talks to the server; the client only sees `api.github.com`.)*

Today you'll find these in GitHub's API. The part headings below say which constraint each part is about.

##### Part 2 — Predict, then probe · Uniform interface: resources (15 min)
We'll look at a handful of GitHub API URLs *before* hitting them. You predict what each returns. Then we hit them and compare.

For each URL, predict: the **status code**, whether you get **one object or a list**, and **one field** you expect to see.

1. `https://api.github.com/users/octocat`
2. `https://api.github.com/users/octocat/repos`
3. `https://api.github.com/repos/torvalds/linux`
4. `https://api.github.com/users/this-user-does-not-exist-9x7`
5. `https://api.github.com/`

Then probe each one. `-i` shows the status line and headers above the body:

```bash
curl -i -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/users/octocat
```

**How to build a URL.** The URLs you just probed follow a few simple rules:

- A resource is a **noun**, never a verb: `/users`, not `/getUsers`. The HTTP method is the verb.
- A **collection is plural**: `/users`, `/users/octocat/repos`.
- **One item** is the collection plus an id: `/users/octocat`, `/repos/octocat/Hello-World/issues/1`.
- **Nesting** shows "belongs to": `/users/octocat/repos` means octocat's repositories.
- A **singular** name is for something there is only one of: GitHub's `/user` means "the logged-in user", you.

##### Part 3 — Break things on purpose · Uniform interface: status codes (30 min)
A scavenger hunt for status codes. You'll try requests that *should* fail and inspect what comes back. Goal: collect as many distinct status codes as you can, and figure out which method/path combinations produce them.

Some are easy. Some are sneaky (try to find a `422`). When you find a code you don't know, look it up in MDN's [list of HTTP status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status). We will collect all your findings on the blackboard.

##### Part 4 — Statelessness and caching are part of the protocol (25 min)
Response headers are the API telling about itself. We'll look at `ETag`, `Cache-Control`, and the rate-limit headers — and use conditional requests (`If-None-Match`) to make calls that *don't count against your rate limit*.

- `ETag`: a fingerprint of the response. If the data changes, the `ETag` changes.
- `Cache-Control`: how long the response may be reused before asking again. GitHub sends `max-age=60`, which means 60 seconds.
- `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`: how many requests you get per hour, how many you have left, and when the count starts over.
- `If-None-Match`: a header *you* send, containing the `ETag` you got last time. If nothing has changed, GitHub answers `304 Not Modified` with no body, and the request doesn't count against your rate limit.

##### Part 5 — Follow the links · Uniform interface: hypermedia (HATEOAS) (20 min)
**HATEOAS** ("Hypermedia As The Engine Of Application State") is one of the REST ideas: an API response should contain links to what you can do or see next, just as a web page does. In theory, a client only needs to know one starting address and can find everything else by following links.

Look at a single repository response, for example `https://api.github.com/repos/octocat/Hello-World`. Count the `*_url` fields. We'll try to navigate from a user to a specific issue without typing a single URL — only by following links inside responses. Then we'll talk about why almost no real client actually does this.

Start here and follow the trail:

1. `https://api.github.com/users/octocat`: find `repos_url` and follow it.
2. In the list of repositories, find `Hello-World` and follow its `url`.
3. In the repository, find `issues_url`: `https://api.github.com/repos/octocat/Hello-World/issues{/number}`. The `{/number}` part is a template you fill in yourself. Use issue `1`.
4. In the issue, follow `comments_url`.

Look at step 3: is filling in a template still "following a link"?

##### Part 6 — API archaeology (45 min, in pairs)
Each pair picks one mystery and investigates it: what URI shape, what method, what status codes, what surprised you. Examples:

- Star a repo, then unstar it. What methods? What status codes?
- Create an issue, edit it, close it. Follow the full lifecycle.
- Find every way GitHub returns `422`.
- What's the difference between `/user` and `/users`?
- Page through a user's repositories. How does the API tell you there's a next page?

##### Part 7 — What we just learned · The REST constraints (30 min)
Where we saw each constraint today:

- **Client–server:** `curl` and GitHub share nothing but HTTP. Any client (`curl`, a browser, a script) talks to the server the same way.
- **Statelessness:** every request carries everything the server needs, including your token. GitHub doesn't remember you between calls (Parts 1 and 4).
- **Cacheability:** responses say whether and for how long they may be reused (`Cache-Control`, `ETag`), and a `304` saves both data and rate limit (Part 4).
- **Uniform interface:** the same few rules everywhere: resources with URLs, the same methods, the same status codes, and links to what comes next (Parts 2, 3 and 5).
- **Layered system:** you can't tell whether you're talking to GitHub's own servers or to something in front of them, like a cache, and you don't need to.

#### Exercise

Sketch a REST API for a small domain you care about (a library, a recipe book, a habit tracker, anything). Just URLs + methods + status codes — no implementation. Bring it to session 11, where we'll do versioning, pagination, and error shapes on top of it.

#### Investigation (after class)

Sharpen what you noticed by interrogating an LLM about GitHub's API and **verifying every central claim** with a real `curl` call or the GitHub REST docs. Pick **three** of the four:

1. **Prompt 1 — Why does GitHub return `404` when `403` would be more honest?** (Preventing existence leakage of private repos; verify with your own private repo with/without token.)
2. **Prompt 2 — Star a repo: idempotent or not?** (`PUT` to star, `DELETE` to unstar; run twice in a row and verify status codes and idempotency.)
3. **Prompt 3 — `If-None-Match` and the rate limit:** Compare 5 normal unauthed GETs vs 5 conditional GETs returning `304` against `X-RateLimit-Remaining` and GitHub's docs.
4. **Prompt 4 — REST cheating (`405 Method Not Allowed` on `DELETE /repos/{owner}/{name}/issues/{n}`):** Why GitHub forbids deleting issues via API (audit trail/history preservation; close instead of delete).

#### Optional

- [optional] Fielding, R. — *Architectural Styles and the Design of Network-based Software Architectures*, dissertation chapter 5 (2000).
- [optional] Tilkov, S. — *REST APIs must be hypertext-driven*.
- [optional] GitHub REST API docs: <https://docs.github.com/en/rest>.

---

### Session 11: Når andre afhænger af dit API (REST API Architecture II)

*Source: `11._rest_api_architecture_2/README.md` & `evalueringer.md`*  
**ITA Software Architecture 2026 Fall**

> I dag bygger I ikke et API. I lader andre bruge det i allerede har lavet, og så ændrer I det, og ser hvad der sker. Det er her, i finder ud af, hvad et API egentlig lover.

#### Dagens spørgsmål

**AI kan ændre et API på 30 sekunder. Hvorfor betragtes det så stadig som dyrt at ændre et API?**

Det kan I svare på, når I går hjem. Ikke fordi I har læst svaret, men fordi I har prøvet det.

#### Læringsmål

Efter i dag kan du:

- forklare, hvad en **API-kontrakt** er, og hvorfor den er en arkitekturbeslutning
- skelne mellem en **breaking** og en **non-breaking** ændring
- ændre et API uden at ødelægge dem, der bruger det (versionering, *tilføj, men fjern aldrig*)
- vurdere, om et API's **fejlsvar** er til at bruge for en klient

#### Før timen

- Hav jeres **notes-service fra session 9** klar og kørende (`docker compose up`). Hvis jeres version ikke virker, så brug eksemplet i `09._Layered_architecture_hands_on/example-node`.
- Sørg for, at jeres version ligger på **GitHub** (Public eller delt med det andet par som Collaborators).
- Hav jeres AI-agent klar. I må bruge den til alt i dag.
- Installér **Insomnia** fra <https://insomnia.rest/download>.

#### Demo · Insomnia i stedet for curl (10 min)

**I dag bruger vi Insomnia i stedet for `curl`.** Det er det samme: I sender en HTTP-request og ser svaret. Men i Insomnia ser I statuskode, headers og JSON på én gang, og I kan gemme jeres requests og sende dem igen.

Kort demo — GitHubs API (fra session 10):
1. **Hent en ressource:** `GET https://api.github.com/users/Ek-Ita-Swa-Iti` (`200 OK`, headers, `x-ratelimit-remaining`).
2. **Noget, der ikke findes:** `GET https://api.github.com/users/<et-navn-der-ikke-findes>` (`404 Not Found` + JSON `message`).
3. **Fra curl til Insomnia:** Indsæt en `curl`-kommando i URL-feltet, fx `curl https://api.github.com/users/Ek-Ita-Swa-Iti/repos` — Insomnia konverterer den til en request.

#### Sådan er I sat sammen

> *Illustration (`images/par-og-roller.svg`): To par. Hvert par har et server-rack mærket API og to studerende, der deler en laptop mærket Klient. Par A kalder Par B's API, og Par B kalder Par A's API.*

I arbejder i **par**, og to par danner en **gruppe**. Hvert par har to roller på samme tid:
- **API-ejer:** I ejer jeres egen notes-service.
- **Klient:** I bygger noget, der bruger det andet pars API.

**Én regel gælder hele dagen: Som klient må I ikke åbne det andet pars kode.** I må bruge Insomnia, prøve jer frem og spørge ejerne. Præcis som hvis API'et tilhørte en anden virksomhed.

#### Del 1: Demo · Det tog 30 sekunder (15 min)

En ny udvikler synes, at feltet `body` er et dårligt navn. Underviseren beder AI'en omdøbe det til `content`. Det tager et halvt minut, koden er pæn, og servicens egen frontend er også opdateret. Så kører klient-scriptet igen — og går i stykker.

**Diskutér i plenum:**
- Hvad gik galt? Var ændringen forkert?
- Hvem opdagede fejlen, og hvornår?
- Hvad ville det koste, hvis klienten var en app på 10.000 telefoner?

#### Del 2: Øvelse · Byg en klient mod et fremmed API (35 min)

**Opgave:** Byg en lille klient til det andet pars notes-API (Node-script, simpel HTML-side eller Insomnia-samling), der kan:
1. vise alle noter
2. vise én note ud fra dens id
3. oprette en ny note

Kør det andet pars API lokalt via `git clone <repo>` og `docker compose up` uden at åbne koden. **Før en spørgeliste** over hver eneste ting, I måtte gætte eller spørge ejerne om (feltnavne, id-type, manglende titel osv.). API-ejerne noterer også alt, de bliver spurgt om.

#### Del 3: Opsamling · Spørgelisten er kontrakten (15 min)

Alt det, en klient skal vide for at bruge et API uden at ringe til ejerne, hedder en **kontrakt**. Den findes altid, men ofte kun i hovedet på den, der har skrevet koden.

**Snak:** Hvilke spørgsmål handlede om det, der virker (felter, URL'er, metoder), og hvilke handlede om det, der går galt (fejl, manglende data)?

#### Del 4: Øvelse · Kunden har et ønske (35 min)

Hvert par trækker et **forandringskort** (krav fra kunden):

| # | Kundens ønske |
|:-:|---|
| 1 | "Feltet `body` skal hedde `content`. Det er det, vi kalder det i forretningen." |
| 2 | "Noter skal kunne have tags." |
| 3 | "Listen over noter er for lang. Vi vil have sider med 10 noter ad gangen." |
| 4 | "Id'er skal være UUID'er i stedet for tal. Det kræver vores nye database." |
| 5 | "Det skal være tilladt at oprette en note uden `body`." |
| 6 | "Fejlbeskeder skal have et fast format med en fejlkode, så vi kan oversætte dem." |
| 7 | "Hver note skal vise, hvornår den er oprettet." |
| 8 | "Man skal kunne slette noter." |

**Arbejdsgang:**
1. **Forudsig først (5 min):** Vil ændringen ødelægge det andet pars klient?
2. **Lav ændringen (15 min):** Brug AI. Push til GitHub.
3. **Sandhedens øjeblik (5 min):** Det andet par kører `git pull`, genstarter jeres API og tester deres klient.
4. **Hvis den gik i stykker (10 min):** Levér ønsket *uden* at ødelægge klienten:
   - **Tilføj, fjern ikke:** send både `body` og `content` i en periode
   - **Ny version:** lad `/v1/` blive, som den er, og lav ændringen i `/v2/`
   - **Gør det valgfrit:** nye felter og parametre har en standardværdi

Klassificér ændringen: **breaking eller non-breaking?**

#### Del 5: Fejljagt · Kan man bruge jeres fejl til noget? (15 min)

Som klient, prøv at ødelægge det andet pars API ved at sende:
- en note uden titel
- ugyldig JSON
- et id, der ikke findes
- et id, der ikke er et tal
- en URL, der ikke findes
- en metode, API'et ikke kender (fx `DELETE`)

Vurdér statuskode og fejlformat for hvert svar, giv ejerne de tre bedste fund, og som API-ejere: ret fejlene og vurdér om rettelsen er breaking eller non-breaking.

#### Del 6: Afrunding · Hvad var dyrt? (15 min)

> *Illustration (`images/tavle-nemt-dyrt.svg`): En tavle delt i to kolonner — "Det var nemt" og "Det var dyrt" — med post-its fra gruppernes oplevelser.*

Tilbage til dagens spørgsmål: **AI kan ændre et API på 30 sekunder. Hvorfor er det så stadig dyrt?** (Fordi udgiften ikke ligger i at ændre serverkoden, men i at koordinere, kommunikere, teste og opdatere alle eksisterende klienter uden at ødelægge kontrakten.)

#### Evalueringer (fra `11._rest_api_architecture_2/evalueringer.md`)

Dagen indledtes med tre midtvejsevalueringer på tavlen:
1. **Midtvejsevaluering (2 post-its):** Gul: *"Faget handler om … og jeg skal bruge det til …"*; Grøn: *"Det, der gør faget sværest at forstå for mig, er …"*
2. **Forståelsesbarometer:** Fem udsagn vurderet på en skala fra *Slet ikke* (1) til *Helt* (5).
3. **Start / Stop / Fortsæt (3 post-its):** Hvad skal vi begynde med, holde op med, og blive ved med i faget?

#### Hvis du vil vide mere

- [valgfrit] Zalando, [*RESTful API Guidelines*](https://opensource.zalando.com/restful-api-guidelines/) — afsnittene om versionering og kompatibilitet (`#compatibility`).

---

### Session 12: Skriv kontrakten ned · OpenAPI

*Source: `12._openapi/README.md` & `evalueringer.md`*  
**ITA Software Architecture 2026 Fall**

> Vi bygger videre på session 11: samme par, samme notes-service. Sidst skrev I en spørgeliste over alt det, I måtte gætte jer til eller spørge ejerne om, før I kunne bruge det andet pars API. Den liste *er* kontrakten. Indtil nu har den kun fandtes på papir og i hovedet på dem, der skrev koden. I dag skriver I den ned som en OpenAPI-specifikation.

#### Læringsmål

Efter i dag kan du:
- skrive en kontrakt ned som en **OpenAPI-specifikation** og tjekke, om den passer med virkeligheden

#### Før timen

- Hav jeres **notes-service** fra session 11 klar og kørende (`docker compose up`).
- Tag jeres **spørgeliste** fra session 11 med.
- Hent Swagger UI hjemmefra: `docker pull swaggerapi/swagger-ui`.

#### Del 1: Øvelse · Skriv kontrakten ned (30 min)

**Som API-ejere:** Beskriv jeres eget API i en **OpenAPI-specifikation** i filen `swagger.json`. Lad en AI skrive den, og få en forklaring på, hvad den indeholder.

Specifikationen skal som minimum have:
- alle endpoints, med metoder og felter
- routes til `GET`, `POST`, `PUT` og `DELETE` (tilføj manglende routes i koden først)
- mindst **ét fejlsvar** pr. endpoint
- en **version** i stien, fx `/v1/notes`
- en `servers`-linje, der peger på jeres API: `"servers": [{ "url": "http://localhost:3000" }]`

**Vis specifikationen i et Swagger UI docker image:**

1. Opret mappen `spec/`, og læg `swagger.json` i den:

```
notes-service/
├── backend/
│   ├── Dockerfile
│   └── src/
├── frontend/
├── spec/
│   └── swagger.json      ← ny
└── docker-compose.yml
```

2. Tilføj Swagger UI i `docker-compose.yml`:

```yaml
  swagger-ui:
    image: swaggerapi/swagger-ui
    ports:
      - "8081:8080"
    environment:
      SWAGGER_JSON: /spec/swagger.json
    volumes:
      - ./spec:/spec:ro
```

3. Kør `docker compose up`, og åbn <http://localhost:8081>.

**Byt og tjek:** Byt `swagger.json` med det andet par. Test det andet pars specifikation mod deres kørende API i **Insomnia** (ændr `servers`-feltet til deres IP-adresse).

##### Importér `swagger.json` direkte i Insomnia
1. Opret et nyt projekt i Insomnia (**+ New Project**).
2. Klik **Import** og vælg det andet pars `swagger.json`.
3. Specifikationen åbner som en fane med navn og version fra `info` (fx **Notes API 1.0.0**) med én request pr. endpoint.
4. Tjek miljøvariablen `base_url` (fra `servers`-feltet).
5. Send requests og tjek:
   - Passer felterne?
   - Får I de statuskoder, som specifikationen lover?
   - Find **mindst ét sted**, hvor specifikationen og API'et ikke siger det samme.

AI'en skrev specifikationen på få sekunder. Men passer den? Og hvem opdager det, hvis den ikke gør? (Spec-vs-implementation drift!)

#### Del 2: Sådan gør de andre

Demo: GitHub beskriver selv `api.github.com` i en OpenAPI-specifikation: [`api.github.com.json`](https://github.com/github/rest-api-description/blob/main/descriptions/api.github.com/api.github.com.json).

Andre kendte offentlige OpenAPI-specifikationer:
- **DMI** (vejrdata, live Swagger UI): <https://opendataapi.dmi.dk/v2/metObs/api>
- **Discord**: [`discord/discord-api-spec`](https://github.com/discord/discord-api-spec/blob/main/specs/openapi.json)
- **OpenAI**: [`openai/openai-openapi`](https://github.com/openai/openai-openapi/blob/main/openapi.yaml)
- **Mistral AI**: [`openapi.yaml`](https://docs.mistral.ai/openapi.yaml)

#### Efter timen

Gem `swagger.json`. I skal bruge den igen i projektet i session 14–17.

#### Evalueringsresultater fra Session 11 (`12._openapi/evalueringer.md`)

- **Faget med jeres egne ord:**
  - *Faget handler om:* Arkitektur / systemer der taler sammen (~9 sedler); Terminalen (~8); Ved ikke helt (~4).
  - *Det sværeste er:* Hvorfor, og hvad skal det bruges til (~7); Tempo og forkundskaber (~6); Materialet (~5); Lange forklaringer og sidespor (~4).
- **Forståelsesbarometer (22 svar, skala 1–5):**
  1. Jeg ved, hvad jeg skal kunne til eksamen: **1,7**
  2. Jeg forstår det, vi arbejder med i timerne: **2,7**
  3. Jeg kan se sammenhængen mellem undervisningsgangene: **2,7**
  4. Jeg ved, hvad jeg skal forberede: **2,4**
  5. Jeg får noget ud af at møde op: **2,3**
- **Start / Stop / Fortsæt (~65 post-its):**
  - *Start:* Hvorfor og hvad der kræves til eksamen; videoer som forberedelse; recap i starten af timen.
  - *Stop:* Sidespor og emner fra næste semester; AI-genereret materiale.
  - *Fortsæt:* Hands-on og små opgaver; Docker Compose-opgaven; det visuelle og tavlegennemgange; hjælp når I spørger; at vi taler sammen. *(Note: This feedback directly shaped Sessions 11–20 into concrete, Danish, visual, hands-on tutorials centered on `notes-service`!)*

#### Sub-folder Summary: `12._openapi/example-node/` (`deploy.sh` & `teardown.sh`)

- **Purpose:** Instructor/demo IaaS deployment scripts that spin up a fresh **Azure VM** running the `notes-service` stack (`backend` + `mongo` + `swagger-ui`) so students can hit a shared remote API and Swagger UI from their own laptops over the network.
- **`deploy.sh` (88 lines):**
  - Idempotently creates Azure Resource Group `rg-swa-notes-openapi` (default `swedencentral`) and VM `vm-notes` (`Standard_B2s`, `Ubuntu2404`, Standard public IP, auto-generated SSH keys), all overridable via environment variables.
  - Opens firewall ports `3000` (API) and `8081` (Swagger UI) via `az vm open-port`.
  - Waits for SSH readiness, installs Docker on the VM if missing (`get.docker.com`), and streams `backend`, `spec`, and `docker-compose.yml` over SSH using `tar | ssh ... tar -xzf`.
  - **Key OpenAPI networking detail:** Runs `sed` *only on the VM's copy* of `spec/swagger.json` to prepend `{ "url": "http://<VM_IP>:3000" }` before `http://localhost:3000` in `servers`. Why? Because Swagger UI's "Try it out" executes inside the user's browser — if `servers` only listed `localhost:3000`, clicking "Try it out" would call the student's own laptop instead of the remote Azure VM!
  - Runs `sudo docker compose up -d --build` and polls `http://$IP:3000/v1/notes` until the API responds.
- **`teardown.sh` (23 lines):**
  - Cleanly deletes the entire Azure resource group (`az group delete --name "$RESOURCE_GROUP" --yes`, removing VM, disk, IP, NSG, VNet in one operation) and cleans up the custom SSH `known_hosts_azure_notes` file, with an interactive `[y/N]` confirmation prompt (skippable with `-y`).
- **What we learned:** Concrete example of Session 5's IaaS model (provision VM → install Docker → deploy containers → tear down resource group cleanly) and how OpenAPI's `servers` field interacts with browser-based clients like Swagger UI.

---

### Sessions 14–17: Project — Small Distributed System

*Source: `14-17._project_distributed_system/README.md`*  
**ITA Software Architecture 2026 Fall | 4 × 3 hours | Project block (no new teaching)**

> A four-session working block. Students design and partially implement a small distributed system, built as a modular monolith, applying the architecture concepts from the course so far.

*Project brief to be drafted by the teacher before the semester starts.*

---

## Part IV — Data Architecture & Semantic Search (Sessions 18–19)

### Session 18: Dataarkitektur · Søg på betydning med en vektordatabase

*Source: `18._data_architecture/README.md` & `ollama-docker-insomnia-tutorial.md`*  
**ITA Software Architecture 2026 Fall**

> Søg på "motion" i en almindelig database, og du finder kun sider, hvor ordet "motion" står. Men siden om løb handler jo også om motion.
>
> En almindelig database sammenligner bogstaver. I dag skal vi arbejde med en database, der sammenligner **betydning**: en vektordatabase. I finder ud af, hvordan den virker, og hvorfor det overhovedet er muligt at søge på den måde.

#### Dagens spørgsmål

**Hvordan kan en database finde siden om løb, når I søger på "motion", og ordet ikke står på siden?**

#### Læringsmål

Efter i dag kan du:

- forklare, hvad en **embedding** er: en tekst lavet om til en liste af tal, hvor tekster, der betyder det samme, får tal, der ligger tæt på hinanden
- forklare, **hvorfor man kan søge** i en vektordatabase: at søge er at finde de punkter, der ligger tættest på
- bruge en **vektordatabase** (Qdrant) og se, hvad der bliver gemt i den
- forklare, at den samme idé virker for andet end tekst, fx **musik**: Alt, der kan laves om til tal, kan søges på betydning
- selv lave en tekst om til en embedding via et **API** (Ollama) og læse svaret

#### Før timen

Byg eksemplet hjemmefra. Første gang hentes en embedding-model (ca. 120 MB), og det tager et par minutter.

```bash
cd 18._data_architecture/example-search-engine
docker compose up --build
```

Åbn <http://localhost:8080>. Kan I søge, er I klar.

Hent også Ollama-imaget til Del 5. Det fylder ca. 8 GB, så gør det hjemmefra:

```bash
docker pull ollama/ollama
```

Det her er det, vi ender med at bygge på onsdag i session 19: jeres notes-service med Ollama og Qdrant. Det **rosa** er det nye.

```mermaid
flowchart LR
    browser["Browser<br/>frontend :8080"]

    subgraph backend["backend-container :3000"]
        direction TB
        server["presentation/<br/>server.js"]
        service["application/<br/>notesService.js"]
        mongoRepo["persistence/<br/>notesMongoDBRepository.js"]
        vectorRepo["persistence/<br/>notesVectorRepository.js"]
        embed["persistence/<br/>embeddingModel.js"]
        server --> service
        service --> mongoRepo
        service --> embed
        service --> vectorRepo
    end

    mongo[("MongoDB :27017<br/>sandhedskilden")]
    ollama["Ollama :11434<br/>model: bge-m3"]
    qdrant[("Qdrant :6333<br/>søgeindeks")]
    swagger["Swagger UI :8081<br/>spec/swagger.json"]

    browser -- "HTTP /v1/notes" --> server
    browser -- "dokumentation" --> swagger
    mongoRepo -- "mongodb://mongo:27017" --> mongo
    embed -- "http://ollama:11434" --> ollama
    vectorRepo -- "http://qdrant:6333" --> qdrant

    classDef ny fill:#fde2e7,stroke:#d9546e,stroke-width:2px,color:#000
    class service,embed,vectorRepo,ollama,qdrant ny
```

#### Del 1: To søgninger, samme side

Eksemplet er en lille **søgemaskine** over 20 opdigtede hjemmesider. Hver søgning køres to gange, og I ser begge resultater side om side:

- **Venstre:** MySQL og den SQL, der bliver kørt
- **Højre:** Qdrant og de trin, søgningen går igennem

> **Miniøvelse (i par):** Søg på `kaffe`, `billig kaffe`, `motion`, `ferie i Italien`, `spare penge` og skriv ned, hvad MySQL hhv. Qdrant finder.
> - Hvorfor finder MySQL ingenting på "motion"? Se på SQL'en.
> - Hvorfor finder MySQL "billig kaffe", men ikke "kaffe billig"? Prøv det.
> - Qdrant finder sider, hvor ingen af ordene står. **Hvordan kan den det?**

#### Del 2: Betydning som tal

Forestil jer et koordinatsystem med to akser, x og y:
- **x:** "noget man drikker" (0 = slet ikke, 10 = helt sikkert)
- **y:** "noget med motion" (0 = slet ikke, 10 = helt sikkert)

Vi sætter ordene **kaffe, espresso, te, løb, yoga, elregning, beer pong** ind som punkter. *(Illustration `images/embedding-2d.svg`: Løb og yoga ligger øverst til venstre, kaffe/espresso/te nederst til højre, elregning nede ved 0,0, og beer pong i midten til højre.)*

**Det, vi lige har tegnet, er en embedding.** Hvert ord er blevet til to tal, fx kaffe = `[9, 1]`. Ord, der betyder noget lignende, ligger tæt på hinanden. Og at **søge** er bare at spørge: *Hvilke punkter ligger tættest på det her?* *(Illustration `images/embedding-2d-soegning.svg`: `cappuccino` placeres nederst til højre, og en cirkel omkring det rammer kaffe, espresso og te.)*

##### En akse mere: z = energi

Kaffe og te ligger næsten oven i hinanden. Det samme gør løb og yoga. Så vi tilføjer en tredje akse — **z:** "giver energi" (0–10):

| Ord | x (drikker) | y (motion) | z (energi) |
|-----|:-----------:|:----------:|:----------:|
| kaffe | 9 | 1 | **8** |
| espresso | 10 | 0.5 | **10** |
| te | 8 | 2.5 | **3** |
| løb | 1 | 9 | **8** |
| yoga | 1.5 | 8 | **2** |
| beer pong | 8 | 6 | **5** |
| elregning | 0.5 | 0.5 | **0** |

*(Illustration `images/embedding-3d.svg`: 3D-koordinatsystem hvor kaffe/espresso og løb ligger dybt inde på z-aksen, mens te og yoga ligger tæt ved forkanten.)* Hver ny akse fanger en ny slags lighed. Jo flere akser, jo finere forskelle kan man se.

##### Fra 2 tal til 384 tal

En rigtig **embedding-model** gør det samme, men:
- med **384 tal** i stedet for 2 (384 akser)
- for hele sætninger, ikke kun ord
- ingen har valgt akserne — modellen har selv lært dem ved at læse enorme mængder tekst.

Hvor tæt to tekster er, måles med **cosine similarity**: Peger de to pile i samme retning? `1` betyder præcis samme retning, og jo lavere tallet er, jo mindre har de med hinanden at gøre.

En **vektordatabase** er en database, der er bygget til ét spørgsmål: *Hvilke punkter ligger tættest på det her?* Og den kan svare hurtigt, også når der er millioner af punkter.

#### Del 3: Kig ind i vektorsøgningen

Søg på "kaffe" igen, og følg trin 2 og 3 i højre side:
2. **Embedding-modellen** laver teksten om til 384 tal. Striben viser dem: én tynd streg pr. tal, orange for positive og blå for negative.
3. **Qdrant** får de 384 tal og svarer med de 5 nærmeste punkter (`id`, `score` og `payload`). Der står ingen tekst i request'en — kun tal.

**Åbn Qdrant-dashboardet** på <http://localhost:6333/dashboard> → **Collections** → `pages` og tjek antal punkter og payload.

**Søg på "rumfart":** Ingen af siderne handler om rumfart, men Qdrant returnerer alligevel 5 svar med lavere `score`.

> **Vigtigt:** En vektordatabase finder *altid* de nærmeste punkter, også selvom de ligger langt væk. Den siger aldrig "ingen resultater" af sig selv. Det er jeres job at bestemme, hvornår en `score` er for lav.

#### Del 4: Demo: musik i Spotify

Den samme idé virker for musik: Spotify sammenligner egenskaber/embeddings (tempo, stemning, instrumentering, lytteadfærd osv.) og har selv bygget open source-værktøjer til hurtig nearest-neighbor-søgning: først **Annoy** og senere **Voyager**.

#### Del 5: Lav jeres egne embeddings — Tutorial: Embeddings med Ollama i Docker og Insomnia

*Source: `18._data_architecture/ollama-docker-insomnia-tutorial.md`*

I denne tutorial kører du en embedding-model lokalt i Docker og kalder den fra Insomnia — gratis, lokalt, uden API-nøgler (~10 GB diskplads; `ollama/ollama`-imaget fylder ~8 GB pga. GPU-biblioteker).

1. **Start Ollama i Docker:**
   ```bash
   docker run -d -p 11434:11434 --name ollama ollama/ollama
   ```
   Tjek `docker ps` og åbn `http://localhost:11434` ("Ollama is running").

2. **Hent en embedding-model:**
   ```bash
   docker exec ollama ollama pull nomic-embed-text
   docker exec ollama ollama list
   ```
   **Valg af model:**

   | Model | Dimensioner | Bemærkning |
   |---|---|---|
   | `all-minilm` | 384 | Meget lille og hurtig |
   | `nomic-embed-text` | 768 | God standard, mest til engelsk |
   | `bge-m3` | 1024 | Flersproget, bedst til dansk tekst |

   Til dansk tekst: `docker exec ollama ollama pull bge-m3`.

3. **Kald API'et fra Insomnia:**
   - `POST http://localhost:11434/api/embed` med JSON body:
     ```json
     { "model": "nomic-embed-text", "input": "Hej verden" }
     ```
   - Svar indeholder `embeddings: [[0.0123, -0.0456, ...]]`, `total_duration`, `load_duration`, `prompt_eval_count`.
   - **Vigtig observation:** Både en kort sætning ("Hej verden") og en lang sætning giver præcis samme vektorlængde (768 for `nomic-embed-text`, 1024 for `bge-m3`). **Vektorens længde afhænger af modellen, ikke af teksten.**
   - **Batch-input:** `"input": ["kat", "hund", "bil"]` returnerer tre vektorer i samme rækkefølge.
   - **List installerede modeller:** `GET http://localhost:11434/api/tags`.
   - **Nyttige kommandoer:** `docker start/stop/logs ollama`, `docker exec ollama ollama list/pull/rm`, `docker rm -f ollama`, `docker rmi ollama/ollama`.

**Refleksionsspørgsmål efter Del 5:**
- Hvorfor giver `nomic-embed-text` (768), `bge-m3` (1024) og søgemaskinens `multilingual-e5-small` (384) forskellige antal tal? (Modellen bestemmer dimensionaliteten.)
- I Insomnia kører modellen i sin egen container og kaldes over HTTP — mens modellen i søgemaskinen (`example-search-engine`) kører *inde i backend-processen*.

#### Optional

- [optional] Qdrant: [What is a vector database?](https://qdrant.tech/articles/what-is-a-vector-database/)
- [optional] Hugging Face: [`multilingual-e5-small`](https://huggingface.co/intfloat/multilingual-e5-small)

---

#### Sub-repo Summary: `18._data_architecture/example-search-engine/`

- **Purpose & Learning Objective:** Interactive side-by-side search engine comparing **exact-string SQL search (MySQL `LIKE`)** against **semantic vector search (Qdrant + embeddings)** over 20 synthetic Danish web pages, demonstrating **Source of Truth vs Rebuildable Index**, **fault isolation**, and **3-layer separation**.
- **Docker Compose Topology (`docker-compose.yml`):**
  - `backend` (`:3000`, env `DB_HOST=mysql`, `DB_PASSWORD=my-secret-pw`, `QDRANT_URL=http://qdrant:6333`, `depends_on: [mysql, qdrant]`). Dependencies: `@huggingface/transformers` (`^3.5.0`) + `mysql2` (`^3.11.0`).
  - `frontend` (`:8080`, static HTML/CSS/JS calling `http://localhost:3000`).
  - `mysql` (`mysql:8.0`, `:3306`, root password `my-secret-pw`) — **Source of Truth**.
  - `qdrant` (`qdrant/qdrant`, `:6333`, dashboard at `/dashboard`) — **Rebuildable Vector Index**.
  - Neither DB mounts a volume, so `docker compose down` resets cleanly to the 20 seed pages.
- **3-Layer Backend Architecture (`backend/src/`):**
  - `presentation/server.js`: Zero-framework Node `http` server with CORS (`GET, POST, OPTIONS`). Knows **only** `application/searchService`. Routes: `GET /v1/search?q=...` (`400` if empty), `GET /v1/pages`, `POST /v1/pages` (`title`, `url`, `body` required → `201`). Catches unhandled errors as `502` so a down DB doesn't crash the process.
  - `application/searchService.js`: Orchestrates both datastores:
    - **Fault-isolated parallel search:** `search(q)` runs `Promise.allSettled([textSearch(q), vectorSearch(q)])`. If MySQL is stopped, Qdrant still returns results; if Qdrant is stopped, MySQL still works and the vector column reports the error cleanly.
    - **Dual-write & source-of-truth ordering:** `addPage()` writes to **MySQL first**, then embeds `passage: ${title}. ${body}` and upserts to Qdrant with the same `id`. If Qdrant is down, the page is still safely stored in MySQL (`{ page, indexed: false, error }`).
    - **Automatic index rebuild:** Lazy `ready()` checks `vectorRepository.count() !== pages.length` on startup (and retries on next search if Qdrant was initially unreachable); if mismatched, re-embeds and upserts every page from MySQL.
  - `persistence/embeddingModel.js`: Runs **`Xenova/multilingual-e5-small`** (`dtype: "q8"`, ~120 MB quantized, 384 dimensions) **in-process** via `@huggingface/transformers` with `pooling: "mean", normalize: true` (unit vectors for cosine similarity). **Build-time caching trick:** `backend/Dockerfile` runs `RUN node src/persistence/embeddingModel.js` during `docker build` so the ~120 MB weights are baked into the image (`.models/`) rather than downloaded at runtime. Uses E5's required asymmetric prefixes: `passage: ` for stored pages, `query: ` for searches.
  - `persistence/pagesMySQLRepository.js`: `mysql2/promise` pool with `connectWithRetry(30, 2000)`, creates `search_db` with **`utf8mb4_danish_ci`** collation (case-insensitive + proper `æ, ø, å` sorting), seeds 20 pages, and uses `pool.format()` so `search()` returns the **exact SQL `LIKE` query** + timing (`ms`) for display in the UI.
  - `persistence/pagesVectorRepository.js`: Calls Qdrant's REST API directly with built-in `fetch` (no SDK). `ensureCollection(384)` retries up to 30 times and creates collection `pages` with `{ size: 384, distance: "Cosine" }`. `upsert()` stores `{ id, vector, payload: { title, url, body } }` (`wait=true`). `query()` calls `/collections/pages/points/query` with `with_payload: true, with_vector: true` so Qdrant answers directly with full page content + vectors without querying MySQL.
  - `persistence/seedPages.js`: 20 synthetic Danish pages on `.example` domains covering coffee (`Kaffens historie`, `espressomaskine`, `cappuccino`, `Bønner fra Etiopien`, `Billig kaffe i Netto`), tea, exercise (`løbe`, `yoga`, `fodbold`), travel (`Rom`, `Paris`), finance (`elregningen`, `budget`), food (`surdejsbrød`, `pasta`), health (`søvn`), tech (`Docker`, `Git`), car (`vinterdæk`), and pets (`hvalp`) — deliberately mixing pages that contain literal search words with semantically related pages that don't.
- **Frontend Educational Instrumentation (`frontend/public/app.js`):**
  - Left column shows exact MySQL SQL, row count, latency, and `<mark>`-highlighted character matches.
  - Right column shows the `query: ...` input text, a **384-pixel canvas color strip** visualizing every embedding float (orange = positive, blue = negative, opacity = magnitude), shortened vector preview, raw Qdrant `POST /collections/pages/points/query` request & response JSON, similarity score bars (`score 0.xxx`), and each result's own 384-dim strip for visual comparison.
  - Bottom form lets students insert a live page and immediately see MySQL save + Qdrant indexing (or graceful degradation when Qdrant is stopped).
- **What We Learned:**
  - Exact lexical matching (`LIKE '%...%'`) fails on synonyms, concepts, and word order (`billig kaffe` vs `kaffe billig`), whereas embeddings capture semantic proximity via cosine similarity.
  - Vector databases always return top-K nearest neighbors regardless of relevance (no built-in "zero results" concept without a `score_threshold`).
  - Keeping the relational/document DB as **Source of Truth** and the vector DB as a **rebuildable index** protects data integrity when the index fails or when switching embedding models.

---

### Session 19: Dataarkitektur 2 · Semantisk søgning i jeres notes-service

*Source: `19._data_architecture_2/README.md`*  
**ITA Software Architecture 2026 Fall**

> Vi bygger videre på session 18. I dag bygger I søgefunktionen ind i jeres egen **notes-service**: Ollama laver noterne om til tal, og Qdrant finder de nærmeste noter. Hele dagen er én tutorial.

#### Dagens spørgsmål

**Hvad skal der til, for at jeres notes-service kan finde noten om espresso, når I søger på "kaffe"?**

#### Læringsmål

Efter i dag kan du:

- tilføje en **vektordatabase** (Qdrant) og en **embedding-model** (Ollama) til en eksisterende applikation med Docker Compose
- placere den nye kode i de rigtige **lag**: Hvad hører til i persistence, og hvad hører til i application?
- forklare, hvorfor **MongoDB er sandhedskilden**, og Qdrant er et søgeindeks, der altid kan bygges op igen
- kalde en anden container ved dens **servicenavn**, fx `http://ollama:11434`

#### Før timen

- Hav jeres **notes-service** fra session 12 klar og kørende (`GET`, `POST`, `PUT`, `DELETE` på `/v1/notes` + MongoDB) — eller brug starter-udgaven `19._data_architecture_2/example-node`.
- Opret ny branch: `git switch -c semantisk-soegning`.
- Hent Qdrant-image: `docker pull qdrant/qdrant`.
- Stop evt. standalone Ollama-container fra S18 (`docker stop ollama`) så port `11434` er fri.

#### Overblik: det, I bygger i dag

```mermaid
flowchart LR
    browser["Browser<br/>frontend :8080"]

    subgraph backend["backend-container :3000"]
        direction TB
        server["presentation/<br/>server.js"]
        service["application/<br/>notesService.js"]
        mongoRepo["persistence/<br/>notesMongoDBRepository.js"]
        vectorRepo["persistence/<br/>notesVectorRepository.js"]
        embed["persistence/<br/>embeddingModel.js"]
        server --> service
        service --> mongoRepo
        service --> embed
        service --> vectorRepo
    end

    mongo[("MongoDB :27017<br/>sandhedskilden")]
    ollama["Ollama :11434<br/>model: bge-m3"]
    qdrant[("Qdrant :6333<br/>søgeindeks")]
    swagger["Swagger UI :8081<br/>spec/swagger.json"]

    browser -- "HTTP /v1/notes" --> server
    browser -- "dokumentation" --> swagger
    mongoRepo -- "mongodb://mongo:27017" --> mongo
    embed -- "http://ollama:11434" --> ollama
    vectorRepo -- "http://qdrant:6333" --> qdrant

    classDef ny fill:#fde2e7,stroke:#d9546e,stroke-width:2px,color:#000
    class service,embed,vectorRepo,ollama,qdrant ny
```

- **Når en note gemmes (`POST` eller `PUT`):**
  1. `notesService` gemmer noten i **MongoDB**.
  2. `embeddingModel` sender titel og tekst til **Ollama** (`bge-m3`) og får **1024 tal** tilbage.
  3. `notesVectorRepository` gemmer tallene i **Qdrant** med samme `id` som noten.
- **Når I søger (`GET /v1/notes/search?q=kaffe`):**
  1. `embeddingModel` laver søgeteksten om til 1024 tal.
  2. `notesVectorRepository` spørger **Qdrant**: *Hvilke noter ligger tættest på de her tal?*
  3. Svaret er noterne med en `score`. MongoDB bliver slet ikke spurgt.

**Slutstruktur i backend:**

```
backend/src/
├── presentation/
│   └── server.js                    ← ny route: GET /v1/notes/search
├── application/
│   └── notesService.js              ← ny (eller udvidet): bestemmer rækkefølgen
└── persistence/
    ├── notesMongoDBRepository.js    ← uændret
    ├── embeddingModel.js            ← ny: tekst → tal via Ollama
    └── notesVectorRepository.js     ← ny: tal → Qdrant
```

#### Tutorialens 7 trin

##### Trin 1: Ollama og Qdrant i `docker-compose.yml`
Tilføj `OLLAMA_URL: http://ollama:11434` og `QDRANT_URL: http://qdrant:6333` til `backend`, tilføj `ollama` (`ollama/ollama`, port `11434`, persistent volume `ollama-data:/root/.ollama`) og `qdrant` (`qdrant/qdrant`, port `6333`, *ingen* volume). Kør `docker compose up -d --build` og hent modellen: `docker compose exec ollama ollama pull bge-m3` (~1,2 GB).

*Refleksion:* Fra host hedder Ollama `localhost:11434`, fra backend hedder den `ollama:11434` (Docker-netværket). Ollama har en volume (modellen skal ikke hentes igen), Qdrant har ikke (indekset kan altid genopbygges).

##### Trin 2: Tekst bliver til tal · `backend/src/persistence/embeddingModel.js`
Kalder `POST ${OLLAMA_URL}/api/embed` med `{ model: "bge-m3", input: text }` via indbygget `fetch`, eksporterer `{ embed, DIMENSIONS }` (`DIMENSIONS = 1024`).

*Refleksion:* Hvorfor ligger `embeddingModel.js` i `persistence/` selvom Ollama ikke er en database? Fordi persistence-laget indeholder **al kommunikation med eksterne systemer/tjenester** (databaser, eksterne HTTP-API'er, model-servere).

##### Trin 3: Tallene i Qdrant · `backend/src/persistence/notesVectorRepository.js`
Kalder Qdrants HTTP API (`QDRANT_URL`, collection `notes`) via `fetch` og eksporterer:
- `ensureCollection(dimensions)` — opretter `notes` med `{ size: dimensions, distance: "Cosine" }` hvis den ikke findes
- `upsert(note, vector)` — gemmer `{ id: note.id, vector, payload: { title, body } }` (`PUT .../points?wait=true`)
- `remove(id)` — sletter punkt (`POST .../points/delete?wait=true`)
- `count()` — tæller punkter (`exact: true`)
- `query(vector, limit = 3)` — returnerer top-3 nærmeste punkter mappet til `{ id, score, title, body }`

*Refleksion:* Samme `id` i Qdrant og MongoDB gør opdatering (`upsert` passer til både `POST` og `PUT`) og sletning entydig. Skift til en model med 768 dimensioner bryder en eksisterende 1024-dim collection — collection'en må slettes og genopbygges.

##### Trin 4: Application-laget · `backend/src/application/notesService.js`
Ejer orkestrering og rækkefølge (`server.js` kender nu *kun* `notesService`):
- `create` / `update`: skriver til **MongoDB først**, kalder derefter `index(note)` (som fanger Qdrant/Ollama-fejl og logger dem, så noten stadig gemmes sikkert i sandhedskilden).
- `remove`: sletter i MongoDB først; hvis slettet, forsøges sletning i Qdrant (fejl fanges/logges).
- `rebuildIndex()`: ved opstart sammenlignes antal noter i MongoDB med `notesVectorRepository.count()`; ved forskel genindekseres alle noter.
- `search(q)`: `ensureCollection` → `embed(q)` → `query(vector)`.
- `findAll` / `findById`: passerer gennem `notesService` så presentation-laget aldrig taler direkte med persistence (undgår "shortcut"-fejlmønsteret fra S8).

##### Trin 5: Søge-endpointet · `backend/src/presentation/server.js`
1. Skift `require` til `const notesService = require("../application/notesService");` og brug `notesService` overalt.
2. Tilføj `GET /v1/notes/search` (før `/v1/notes`): returnerer `400` hvis `q` mangler, `200` med søgeresultater, eller `503 { error: "Search is unavailable" }` hvis Ollama/Qdrant fejler.
3. Kald `notesService.rebuildIndex()` i `server.listen(...)` callback.

Test bl.a. med `"Espresso" / "Maskinen skal afkalkes"` → `GET /v1/notes/search?q=kaffe` og `"Cykel" / "Ny slange til baghjulet"` → `GET /v1/notes/search?q=transport`.

##### Trin 6: Ødelæg det (Resiliens-eksperiment)
1. `docker compose stop qdrant` → `GET /v1/notes` virker stadig (`200`), søgning giver `503`.
2. Opret ny note mens Qdrant er nede → gemmes i MongoDB (`201`).
3. `docker compose start qdrant` → ny note mangler stadig i Qdrant.
4. `docker compose restart backend` → `rebuildIndex()` opdager forskellen og genopbygger hele indekset.
5. `docker compose rm -sf qdrant` → `docker compose up -d qdrant` → `docker compose restart backend` → tom Qdrant uden volume genopbygges fuldstændigt fra MongoDB.

**Pointe:** Qdrant kan altid bygges op igen ud fra MongoDB (sandhedskilden) — men man kan ikke nøjes med Qdrant som eneste kilde (især når datamodellen vokser med felter, relationer, transaktioner osv.).

##### Trin 7: Byg videre (Udvidelser)
1. **Søgefelt i frontend** (`index.html` + `app.js` der kalder `GET /v1/notes/search?q=...` og viser titel + `score`).
2. **Opdatér kontrakten** (`spec/swagger.json` med `/v1/notes/search`, parameter `q`, svar `200`, `400`, `503`).
3. **Sæt en `score_threshold`** i Qdrant-forespørgslen — *arkitekturspørgsmål:* Hører tærskelværdien til i persistence-laget eller bør application-laget bestemme den? (Application/domain-regel, sendt ned som parameter til persistence!)
4. **Skift model** til `nomic-embed-text` (768 dim) og oplev dimensionalitets-mismatch i Qdrant + sletning/genopbygning af collection.

#### Optional
- [optional] Qdrant: [Points og search](https://qdrant.tech/documentation/concepts/points/)
- [optional] Ollama: [API-dokumentation for `/api/embed`](https://github.com/ollama/ollama/blob/main/docs/api.md)

---

#### Sub-repo Summary: `19._data_architecture_2/example-node/`

- **Purpose & Learning Objective:** Clean **starting checkpoint** for Session 19 representing the state of `notes-service` after Sessions 11–12 (before adding `application/notesService.js`, Ollama, or Qdrant).
- **What Changed Compared to Session 09's `example-node`:**
  - **Versioned full-CRUD REST API (`/v1/notes`):** `GET /v1/notes`, `POST /v1/notes` (`201`), `GET /v1/notes/:id` (`200`/`404`), `PUT /v1/notes/:id` (`200`/`400`/`404`), `DELETE /v1/notes/:id` (`204`/`404`), plus CORS preflight (`OPTIONS` → `204`, `Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`, `Access-Control-Allow-Headers: Content-Type`).
  - **Expanded async persistence contract:** Both `notesMongoDBRepository.js` (active, `mongo:8`) and `notesRepository.js` (in-memory fallback) implement all 5 async methods: `findAll`, `findById`, `create`, `update`, `remove`.
  - **Danish seed notes designed for semantic search testing:** `1: "Indkøb" ("Mælk og brød")`, `2: "Espresso" ("Maskinen skal afkalkes")`, `3: "Møde" ("Flyttet til torsdag")` — where `"Espresso"` intentionally omits the word `"kaffe"`.
  - **OpenAPI 3.0.3 contract (`spec/swagger.json`, v1.0.0) + Swagger UI (`:8081`):** Formally specifies `/v1/notes`, `/v1/notes/{id}`, reusable schemas (`Note`, `NoteInput`, `Error`), reusable error responses (`BadRequest`, `NotFound`), and `servers: [{ url: "http://localhost:3000" }]`.
  - **Still intentionally 2-layer** (`presentation/server.js` → `persistence/notesMongoDBRepository.js`, no `application/` folder yet) so students build the application layer themselves in Step 4 of Session 19.
- **Architectural Comparison S18 vs S19:** In S18 (`example-search-engine`), the embedding model (`multilingual-e5-small`, 384 dim) ran **in-process** inside the Node.js container. In S19 (`notes-service`), embedding inference is extracted to a **separate containerized service (`ollama`, `bge-m3`, 1024 dim)** called over HTTP inside the Docker network — trading an extra container and network hop for language-agnostic model hosting and easy model swapping.

---

## Part V — Security Architecture & Exam Project (Sessions 20–29)

### Session 20: Sikkerhedsarkitektur · Hvor ligger jeres *secrets*?

*Source: `20._security_architecture/README.md`*  
**ITA Software Architecture 2026 Fall**

> I har brugt *secrets* hele semestret: API-nøgler, GitHub-tokens og databasepasswords. I dag ser vi, hvor hurtigt en *secret* bliver fundet, når den ligger forkert, og så rydder I op i jeres egen kode.

#### Eksamensdatoer

4.–5. samt 7.–8. januar

#### Dagens spørgsmål

**Hvor ligger jeres *secrets*, og hvem kan læse dem lige nu?**

#### Læringsmål

Efter i dag kan du:

- flytte en *secret* ud af koden og ind i en `.env`-fil, der ikke kommer i Git
- finde *secrets* i et repo, også i Git-historikken
- handle rigtigt, når en *secret* er lækket: **tilbagekald den først**, ryd op bagefter

#### Før timen

- Hav jeres **notes-service** klar og kørende (`docker compose up`) — eller brug `20._security_architecture/example-node`.
- Hav **Insomnia** klar.
- Hav linket til jeres gruppes repo med den **obligatoriske opgave**.

#### Program

1. Runde 1 · Demo: GitHub fanger et token
2. Runde 2 · *Secrets* ud af compose-filen
3. Runde 3 · Skattejagt
4. Runde 4 · Find *secrets* i jeres aflevering
5. Ekstra · Kræv et token for at slette noter
6. Opsamling

#### Runde 1 · Demo: GitHub fanger et token

Vi laver et rigtigt GitHub-token uden rettigheder, lægger det i en fil i et offentligt repo og kører `git push`.

**Gæt:** Hvad sker der? (GitHub Push Protection / Secret Scanning blokerer eller opdager det øjeblikkeligt.)

Hvis tokenet slipper igennem, scanner både GitHub og bots alle offentlige commits. Så det vigtigste først:

1. **Tilbagekald tokenet**, og lav et nyt
2. Find ud af, om det er blevet brugt
3. Fjern det fra koden, og sørg for, at det ikke sker igen (`.gitignore`, `.env.example`)

**At slette det i en ny commit er ikke nok. Det ligger stadig i historikken og i alle kloner.**

#### Runde 2 · *Secrets* ud af compose-filen

**Demo:** Vi gør det i `example-node`. **I gør det samme** i jeres notes-service:

1. Lav en `.env` ved siden af `docker-compose.yml` (generér tilfældigt password med `openssl rand -hex 32`):
   ```
   MONGO_PASSWORD=et-langt-password
   ```
2. Brug værdien i `docker-compose.yml` i stedet for passwordet:
   ```yaml
     backend:
       environment:
         MONGO_URL: mongodb://notes:${MONGO_PASSWORD}@mongo:27017

     mongo:
       environment:
         MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASSWORD}
   ```
3. Tilføj `.env` til `.gitignore`. Lav en `.env.example` med `MONGO_PASSWORD=` uden værdi, og commit den.
4. Genstart med `docker compose down` og `docker compose up -d`. **MongoDB sætter kun passwordet, når den starter med en tom database.**

**Færdig når:** `git status` ikke viser `.env`, og `GET /v1/notes` virker i Insomnia.

**Prøv bagefter:** `docker compose config`. Hvad står der? Hvem kan læse passwordet nu? *(Docker Compose indlæser `.env` og printer den færdig-interpolerede konfiguration med passwordet i klartekst i terminalen — alle med adgang til host/Docker-daemon/CI-logs kan stadig læse det, så man skal aldrig logge `docker compose config` offentligt.)*

#### Runde 3 · Skattejagt

Sofie har lavet en lille notes-app og gemt **5 *secrets*** i den. Nogle står i filerne, og én er slettet igen, men ligger stadig i historikken. Find dem alle:

```bash
bash skattejagt/lav-repo.sh
cd skattejagt-repo
```

Brug jeres editor, `git log -p` og `git show <commit>`. Brug kun AI til at få hjælp til Git-/terminalkommandoer, ikke til at lede efter *secrets*. For hver af de 5: angiv *hvor* den ligger (fil eller commit), og *hvem* der kan se den.

#### Runde 4 · Find *secrets* i jeres aflevering

Klon jeres gruppes repo med den obligatoriske opgave på ny (`git clone <url> tjek-aflevering`) og giv jeres AI-agent denne prompt:

```text
Find alle secrets i dette Git-repo: passwords, API-nøgler, tokens og URL'er med
brugernavn og password i. Søg både i filerne nu og i hele Git-historikken
(git log -p --all). Tjek også, om .env står i .gitignore.

Lav en tabel: Hvad, Hvor (fil og linje eller commit), og om den er rigtig eller
bare et eksempel. Skriv aldrig en hel secret ud, kun de første 4 tegn og ****.
Ret ikke noget.
```

Er en *secret* rigtig: **tilbagekald den først**, flyt den derefter ud i `.env`.

**Tænk over:** Agenten har lige læst alle jeres *secrets* og sendt dem til en AI-udbyder. Er de så lækket? *(Vigtig sikkerhedsovervejelse om tredjeparts-LLM'er og fortrolighed!)*

#### Ekstra · Kræv et token for at slette noter

Lås `POST`, `PUT` og `DELETE` med et bearer token (`401 Unauthorized`):

1. Tilføj `NOTES_API_TOKEN=…` til `.env`, og send den videre til backend i `docker-compose.yml`:
   ```yaml
         NOTES_API_TOKEN: ${NOTES_API_TOKEN}
   ```
2. I `server.js`, lige efter `OPTIONS`-tjekket:
   ```js
   const token = process.env.NOTES_API_TOKEN;
   if (["POST", "PUT", "DELETE"].includes(req.method) &&
       (!token || req.headers.authorization !== `Bearer ${token}`)) {
     return send(res, 401, { error: "Missing or invalid token" });
   }
   ```
   *(Bemærk fail-closed design: `!token` sikrer, at hvis miljøvariablen mangler, afvises alle skriveoperationer i stedet for at stå åbne!)*

**Færdig når:** `DELETE /v1/notes/1` i Insomnia giver `401` uden token og virker med headeren `Authorization: Bearer <token>`.

#### Opsamling

Tilbage til dagens spørgsmål: **Hvor ligger jeres *secrets* nu, og hvem kan læse dem?**

#### Optional

- [optional] GitHub Docs: [About secret scanning](https://docs.github.com/en/code-security/secret-scanning/about-secret-scanning)
- [optional] OWASP: [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)

---

#### Sub-repo Summaries for Session 20

##### 1. `20._security_architecture/example-node/` (Final Evolved 3-Layer Notes-Service)

- **Purpose & Learning Objective:** Complete reference implementation of the `notes-service` **after** Session 19's semantic search tutorial, serving as the working codebase for Session 20's secrets-hardening and token-auth exercises.
- **Full 3-Layer Architecture (`backend/src/`):**
  - `presentation/server.js`: Imports **only** `../application/notesService`. Exposes `GET /v1/notes/search?q=...` (`200`/`400`/`503`), `GET /v1/notes`, `POST /v1/notes`, `GET/PUT/DELETE /v1/notes/:id`, and triggers `notesService.rebuildIndex()` on startup.
  - `application/notesService.js`: Orchestrates MongoDB (source of truth) → Ollama `bge-m3` (1024-dim embeddings) → Qdrant (`notes` collection, Cosine distance, top-3 results). Handles graceful degradation if Qdrant/Ollama is unavailable during writes and automatic startup index rebuild.
  - `persistence/`: `notesMongoDBRepository.js` (active source of truth), `notesRepository.js` (in-memory fallback), `embeddingModel.js` (`http://ollama:11434/api/embed`, `bge-m3`, 1024 dims), `notesVectorRepository.js` (`http://qdrant:6333`).
- **Frontend & OpenAPI Contract Updates:**
  - `frontend/public/index.html` + `app.js`: Adds a semantic search form (`#search-form`, `#q`) calling `GET /v1/notes/search?q=...` and rendering hits with `(score 0.xxx)`.
  - `spec/swagger.json` (bumped to **OpenAPI 3.0.3, `version: 1.1.0`** — a non-breaking minor version bump): Documents `/v1/notes/search` with required query param `q`, `200` array of `SearchHit` (`id`, `score`, `title`, `body`), `400`, and `503`.
- **Docker Compose Topology & Notable Patterns (`docker-compose.yml`):**
  - **7 services:** `backend` (`:3000`), `frontend` (`:8080`), `mongo` (`mongo:8`, `:27017`, auth user `notes`), `swagger-ui` (`:8081`), `ollama` (`ollama/ollama`, `:11434`, persistent volume `ollama-data`, healthcheck `ollama list`), **`ollama-init`** (one-shot init container), and `qdrant` (`qdrant/qdrant`, `:6333`).
  - **Automated init-container pattern (`ollama-init`):** Runs `ollama list | grep -q bge-m3 || ollama pull bge-m3` once `ollama` reaches `condition: service_healthy`, then exits. `backend` uses `depends_on: ollama-init: condition: service_completed_successfully`, guaranteeing `bge-m3` is pulled and ready before the backend attempts `rebuildIndex()`.
  - **Secrets externalization (state in repo):** While the README notes the exercise starts from a hardcoded password (`notes123`), the committed `docker-compose.yml` already demonstrates the target `.env` pattern: `MONGO_URL: mongodb://notes:${MONGO_PASS}@mongo:27017` and `MONGO_INITDB_ROOT_PASSWORD: ${MONGO_PASS}`, paired with `.gitignore` containing `.env` and `.env_example` containing `MONGO_PASS=`.

##### 2. `20._security_architecture/skattejagt/lav-repo.sh` (Secrets Treasure Hunt Generator)

- **Purpose & Learning Objective:** Bash script that builds a realistic 6-commit Git repository (`skattejagt-repo/`, authored by "Sofie") hiding **5 classic secret-leak anti-patterns** across files and Git history so students practice auditing repos with `git log -p` / `git show` and analyzing *exposure blast radius* (who can read each secret).
- **The 5 Hidden Secrets & Their Architectural Lessons:**

| # | Commit | Location | Fake Secret | Exposure / Who Can Read It | Architectural Lesson |
|:-:|:------:|----------|-------------|----------------------------|----------------------|
| 1 | Commit 1 (`Backend med MongoDB`) | `docker-compose.yml` (`MONGO_URL` & `MONGO_INITDB_ROOT_PASSWORD`) | `Kaffekop2026` | Anyone with repo read access (public = entire internet). | Never hardcode DB passwords in `docker-compose.yml`; use `${VAR}` + untracked `.env`. |
| 2 | Commit 2 (`Send mail ved nye noter`) → deleted in Commit 3 (`Fjern .env og tilføj .gitignore`) | `.env` (removed from HEAD, still in Git history!) | `MAIL_PASSWORD=Vinter-Ski-4417` | Anyone who clones the repo and runs `git log -p` or `git show`. | **`git rm` + `.gitignore` does NOT erase a leaked secret.** Once pushed, assume compromised → **revoke/rotate first**. |
| 3 | Commit 4 (`Betaling for premium-noter`) | `backend/Dockerfile` (`ENV PAYMENT_API_KEY=...`) | `pk_notes_8c41f0e2b97d4a6e` | Anyone with repo access **AND** anyone who pulls the built Docker image (`docker inspect` / `docker history`). | Never bake secrets into Docker images via `ENV` or `COPY . .`; inject secrets only at runtime. |
| 4 | Commit 5 (`Admin-knap i frontend`) | `frontend/app.js` (`const ADMIN_TOKEN = ...`) | `adm_f3e9a1c07b2d58e4` | **Every end user / browser** visiting the website (DevTools / View Source), plus anyone with repo access. | **Client-side code is public.** Never put privileged tokens or secrets in browser JavaScript; authenticate users per-session on the server. |
| 5 | Commit 6 (`README med deploy-URL`) | `README.md` (`curl -X POST https://deploy:Sommerhus-88@...`) | `Sommerhus-88` (URL Basic Auth) | Anyone reading documentation/README (and anyone seeing shell history or HTTP proxy logs). | Documentation and example commands must use placeholders (`$DEPLOY_PASS`), never real credentials or credentialed URLs. |

---

### Sessions 22–29: Exam Project

*Source: `22-29._exam_project/README.md`*  
**ITA Software Architecture 2026 Fall | 8 × 3 hours | Exam project block (no new teaching)**

> An eight-session working block. Each group finds a real project at a real customer, maps the company's architecture, then designs, implements, and defends an architecture of their own choosing — presented and defended at the exam.

*Exam brief and rubric to be drafted by the teacher before the semester starts.*

---

## Appendix — Running Project Evolution & Architectural Quick Reference

### 1. Evolution of the Running Project (`notes-service`) Across the Course

| Session | Folder | Layers (Backend) | API Contract & Spec | Persistence / External Services | Docker Compose Services | Core Architectural Concept Learned |
|---|---|---|---|---|---|---|
| **08** | `08._layered_architecture/example-node` | 2 (`presentation`, `persistence`) | `/notes`, `/notes/:id` (`GET`, `POST`) | Hardcoded in-memory array (sync) | `backend`, `frontend` | Minimal downward dependency rule (`grep require(`); CORS; browser (`localhost:3000`) vs Docker network |
| **09** | `09._Layered_architecture_hands_on/example-node` | 2 (demo adds 3rd `application` layer on branch `s9-application-layer`) | Same `/notes` (`GET`, `POST`) | **Async** contract swapped across 4 backends: in-memory, JSONPlaceholder API, MySQL 8, MongoDB 7 | `backend`, `db` (MySQL), `mongo`, `frontend` | Maintainability via 1-line persistence swap; async boundary design; stripping storage leaks (`userId`, `_id`); startup retry vs driver queueing |
| **11** | *(student repos)* | 2–3 | Pair-consumed API; breaking vs non-breaking changes; error shapes | MongoDB | `backend`, `mongo`, `frontend` | API contracts as architectural decisions; why changing APIs is expensive even with AI; additive changes & versioning (`/v1/`) |
| **12** | `12._openapi/example-node` (`deploy.sh`/`teardown.sh`) | 2–3 | Versioned `/v1/notes` (`GET`, `POST`, `PUT`, `DELETE`) + **`spec/swagger.json`** (OpenAPI 3.0.3) | MongoDB | `backend`, `mongo`, `frontend`, `swagger-ui` (+ optional Azure VM IaaS deploy) | Formalizing contracts in OpenAPI; Swagger UI & Insomnia import; verifying spec vs implementation drift |
| **19** | `19._data_architecture_2/example-node` → tutorial | **3** (`presentation`, `application`, `persistence`) | Adds `GET /v1/notes/search?q=...` (`200`, `400`, `503`) | MongoDB (**source of truth**) + Ollama (`bge-m3`, 1024 dims) + Qdrant (**rebuildable index**) | `backend`, `frontend`, `mongo`, `swagger-ui`, `ollama`, `qdrant` | Polyglot persistence; placing external services in `persistence/` and orchestration in `application/`; source of truth vs rebuildable index |
| **20** | `20._security_architecture/example-node` | **3** (`presentation`, `application`, `persistence`) | OpenAPI `1.1.0` with `SearchHit`; optional Bearer-token protection (`401`) on `POST`/`PUT`/`DELETE` | MongoDB (authenticated via `${MONGO_PASS}`) + Ollama (`ollama-init` healthcheck/init container) + Qdrant | `backend`, `frontend`, `mongo`, `swagger-ui`, `ollama`, `ollama-init`, `qdrant` | Externalizing secrets (`.env` + `.gitignore` + `.env_example`); fail-closed token auth; Git-history secret auditing; revoke first, clean up second |

### 2. Core Course Vocabulary & Architectural Principles

- **Core Course Method:** *Read structure, not syntax — ask your AI agent, then verify every claim directly against the code/API.*
- **Three Definitions of Architecture (S6):** (1) The parts hardest to change; (2) The decisions you wish you'd made earlier; (3) Whatever the next developer needs to know.
- **Foundational Vocabulary (S6):** **Component** (identifiable part doing one job), **Boundary** (where two parts meet), **Contract** (agreed rules across a boundary), **Convention** (consistent rule the codebase commits to).
- **Six Quality Attributes (S7):** **Performance**, **Scalability**, **Availability**, **Security** (CIA: confidentiality, integrity, availability), **Maintainability**, **Cost**. Always involve **trade-offs**.
- **Quality-Attribute Scenario (S7):** `source → stimulus → environment → artefact → response → response measure` (measurable/falsifiable threshold).
- **Networking & Distributed Reality (S4–S5):** `name → IP (DNS) → port → process → response`; `localhost` (loopback) vs `0.0.0.0` (all interfaces) vs Docker service names (internal container DNS). A network call is *not* a function call (latency, connection refused, timeouts, **partial failure**). Cloud models: **IaaS / PaaS / SaaS** and **on-prem (CapEx)** vs **cloud (OpEx)**.
- **Layered Architecture (S8–S9):** Canonical 4 layers (`presentation`, `application`, `domain`, `persistence`). **Downward-only dependency rule** (strict vs relaxed; arrows = imports, not data flow). Verified by grepping imports, not trusting folder names. Failure modes: **the shortcut** (bypassing layers), **the God-domain / fat controller**, **the anaemic stack**. Bridge to **Hexagonal (Ports & Adapters)** when core owns the interface (as seen inside `mistral-vibe-ek-ita`'s `core/llm/backend/`).
- **REST & API Contracts (S10–S12):** Five REST constraints (**client–server, stateless, cacheable, uniform interface, layered system**); noun-based plural resources (`/v1/notes`), standard methods & idempotency, meaningful status codes (`200/201/204/304/400/401/403/404/405/422/500/503`), conditional caching (`ETag`, `Cache-Control`, `If-None-Match` → `304`), HATEOAS. **Breaking vs non-breaking changes** (rename/remove/type-change = breaking; additive optional fields & `/v2/` versioning = safe). Machine-readable contracts via **OpenAPI (`swagger.json`)** + Swagger UI + Insomnia verification.
- **Data Architecture & Semantic Search (S18–S19):** **Embeddings** map meaning to dense numeric vectors (length fixed by model: `multilingual-e5-small` = 384, `nomic-embed-text` = 768, `bge-m3` = 1024). **Cosine similarity** measures directional closeness; vector DBs (Qdrant) always return nearest neighbors (require explicit `score_threshold`). **Source of Truth** (MySQL/MongoDB) owns canonical data and is written first; **Vector Index** (Qdrant) is derived and rebuildable; fault isolation (`Promise.allSettled` or try/catch on indexing) keeps core reads/writes alive when search is down.
- **Security Architecture & Secrets (S20):** Never commit secrets to Git, Docker Compose, Dockerfiles (`ENV`), client-side JS, or READMEs. Use `.env` (gitignored) + `.env.example` (committed without values). Deleting a secret in a later commit does **not** remove it from Git history — **revoke/rotate first**, audit usage second, clean up third. Protect mutating endpoints with fail-closed Bearer token authentication (`401` vs `403`), and consider confidentiality before sending secrets to external AI agents.
