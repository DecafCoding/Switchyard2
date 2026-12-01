# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Switchyard is a personal app for one user on a home network. It follows YouTube channels, RSS
feeds, GitHub releases, and the weather, summarizes new items with AI jobs, and builds a digest
three times each day. A map on a monitor shows the system at work as a small science fiction
town. It runs on one Ubuntu server.

**Sources → Station Pull → Seen Check → Provider Queue → Robot (Model Call) → Digest Build → Briefing Page.**
Every status change also goes **Database → State File → Map Page**.

The docs in `docs/` are the authority. Read the one that owns the subject before changing it:

| File | Owns |
|---|---|
| `docs/architecture.html` | Stack, storage, pattern, layout, boundaries, failure rules, targets, deployment. Each decision has a `data-decision` slug. |
| `docs/prd.html` | Scope and the build phases |
| `docs/mvp-plan.html` | Problem, user, data model, interfaces |
| `docs/design-system.html` | Everything visual on the Briefing, Status, and Configuration pages |
| `docs/robot-hub-network.html` | The map design, the town layout, and the Blender part names that code controls |

`docs/design-handoff/` is a frozen record. Never edit it and never treat its `reference/` copies
as current.

## Repository Location & Layout

The repo lives at `/home/jason/repos/switchboard2`. Phase 1 created the solution, the app
project with no page yet, the test project, the render scripts, and the map layers. The paths
below are from `docs/architecture.html` (decision `layout`).

```
src/Switchyard/            the one app project
  Features/                one folder for each station and each page
  Shared/                  Providers, Scheduling, State, Data, Config
  wwwroot/map/             map layers and the layer list (render output, committed)
tests/Switchyard.Tests/
art/                       Blender render scripts for the town and its layers
deploy/                    publish script and systemd unit files
```

The Blender models are outside the repo under `/mnt/storage/Blender/`. Only phase 1 needs them.

## Build & Test

```bash
dotnet build
dotnet test
dotnet run --project src/Switchyard
dotnet format
```

Target framework: .NET 10. One solution file at the repo root.

### Migrations

```bash
dotnet ef migrations add <Name> --project src/Switchyard
dotnet ef database update --project src/Switchyard
```

There is one `DbContext`, in `Shared/Data/`. The app applies migrations at start and copies the
database file first as a backup. Do not add a second context.

## Architecture

Vertical Slice in one ASP.NET Core process that runs the jobs and serves the pages. No MediatR,
no repository pattern, no separate front-end build. Use the `DbContext` directly.

- `Features/Weather`, `GitHub`, `News`, `Video`, `Digest`: one folder for each station.
- `Features/Briefing`, `Status`, `Configuration`, `Map`: one folder for each page.
- `Shared/Providers`: every model call, the backup rule, the dollar count.
- `Shared/Scheduling`: the scheduler, the work queues, catch-up after a restart.
- `Shared/State`: station status and the state file writer.
- `Shared/Config`: the typed configuration, its checks, its TOML reader and writer.

**Import rule.** A feature may reference `Shared/`. A feature never references another feature.
`Shared/` never references a feature. The Digest station reads other stations' results from the
database.

### Key Patterns

- **The database is the truth. The state file is a copy.** A job writes status, queue rows, and
  its run record in one transaction. One writer then builds the whole state file from the
  database, writes a temporary file, and renames it over the old one. Never write the state file
  from a feature, and never read status from the file on the server side.
- **The map and the Status page read the same state.** They must agree at all times.
- **No station calls a provider library.** All model calls go through `Shared/Providers`, which
  holds the 5-minute limit, the format check, the backup model, the dollar count, and the move
  to the local model at the limit.
- **A failed call does not repeat on the same model in the same run.** Order: main model, backup
  model, local model. A failed pull waits for the next scheduled run.
- **One work queue and one worker for each provider.** Each robot does one job at a time. Queue
  rows live in the database, so a job that was cut off runs again after a restart.
- **The scheduler is our own.** One background service wakes each minute and compares the
  schedule with the last run time in the database. Do not add Quartz.NET or Hangfire.
- **Each outside service has one small interface** in the feature that uses it. Anthropic uses
  its official .NET library. OpenAI, OpenRouter, DeepSeek, and llama.cpp share one client for
  the OpenAI format.
- **The UI pages are Razor Pages, not Blazor.** The map is one full-screen canvas in plain
  JavaScript with no framework and no build step. The server does no drawing.
- **The map is layered renders.** The page stacks images from `wwwroot/map/` by the layer list
  JSON. Layer and part names come from `docs/robot-hub-network.html`. Do not hand-edit render
  output. Change the script in `art/` and render again.
- **Status colors are reserved.** Green, amber, and red mean station status only. There are two
  approved exceptions on the map: red on the ball of the Nimbus tower means warm weather, and
  the falling letters on a terminal display are green while a robot is at the station.

## Dependency Injection

- Scoped: the `DbContext` and page handlers. Singleton: the state file writer, the scheduler
  and the queue workers (as hosted services). API clients are typed `HttpClient`s through
  `AddHttpClient<>`.
- **Never inject the `DbContext` or any scoped service into a singleton or a hosted service.**
  Open a fresh scope with `IServiceScopeFactory` for each run.

## Configuration

- One TOML file, `config.toml` (on the server: `/etc/switchyard/config.toml`). It binds to typed
  classes in `Shared/Config` and is checked at start and before every save.
- Read and write it with Tomlyn through its syntax tree. **A save must keep the comments and the
  layout of the file.** Each check error carries its TOML key and line number, because the
  Configuration page shows both.
- The app watches the file. A saved change takes effect at once.
- If the file has an error at start, the app starts with the pages and no jobs.
- **Keys** are in `/etc/switchyard/keys.env`, which only root can read. `systemd` passes them to
  the app as environment variables. No page shows or writes a key. No key goes in `config.toml`,
  in the repository, or in a log. In development, set them with `dotnet user-secrets set`.

## Authentication

None. The pages have no login, by decision. The app listens on the home network only. Do not
add a login or open the app to the internet.

## Conventions

- Async for all I/O, with explicit return types.
- Interfaces only at the boundary to an outside service.
- `ILogger<T>` in each class. Never `Console.WriteLine`.
- Typed configuration only. No scattered environment lookups.
- A brief doc comment at the top of every class.
- Follow `docs/design-system.html` for every token, size, and label. Do not add Bootstrap or
  another CSS framework. The fonts are stored in the project, and the pages need no network.
- A change that does not fit a settled decision stops the work. Report it. Do not work around it.
- **No secrets in source or committed config.**

## Testing

- xUnit with plain `Assert`. Data tests use SQLite in memory, not the EF Core InMemory provider.
- Every outside service has a fake. The tests need no network and no key.
- A fake-data mode fills the state with sample stations for the map.
- Name tests for behavior: `MethodName_Condition_ExpectedResult`.

## UI Conventions

- **Title Case For All UI Text** — labels, button text, section headings, page titles, menu
  items, table column headers, tab names, dialog titles, and toast/notification titles.
  Example: "Classic Movies From The 1990's", **not** "Classic movies from the 1990s".
- Title Case applies to headings in generated documentation and reports as well.
- Body copy, help text, validation messages, and log messages stay in sentence case.

## Working With Me (Interaction Rules)

- **Never** present multiple-choice questions, lettered or numbered pick-lists, or
  one-click/tappable answer options.
- Ask questions **conversationally, one at a time**, and wait for the answer before asking
  the next one.
- **Every question carries a recommendation** — your suggested answer plus a one-line reason.
- Always leave room for a typed, free-text reply; never constrain the answer to a fixed set.

## Commit Authorship

- All commits are authored **solely by the user**. Do **not** add Claude, Claude Code, or any
  AI tool as an author, and do **not** append a `Co-Authored-By` trailer for one.
- **No AI attribution anywhere.** Not in commit messages, PR or issue descriptions, code
  comments, XML/doc comments, changelogs, release notes, or documentation. Do not add
  "Generated with…", "🤖", "AI-assisted", or any equivalent marker.
- Write commit messages in the repository owner's voice: what changed and why.
