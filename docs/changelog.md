# Changelog

This changelog is generated automatically from [GitHub Releases](https://github.com/mikeckennedy/listmonk/releases).

## v1.1.38

*2026-12-16* · [GitHub](https://github.com/mikeckennedy/listmonk/releases/tag/v1.1.38)

#### Added

- Async support: every function that makes a request has an awaitable twin with an `_async` suffix (`login_async()`, `subscribers_async()`, `send_transactional_email_async()`, and 39 more), with the same parameters, return values, and errors as its sync function, and full documentation of its own. The twins share the module-level login state, so one `login()` or `login_async()` serves both halves of the API. The three functions that make no request, `set_url_base()`, `get_base_url()`, and `campaign_admin_url()`, have no twin
- Each async call opens its own short-lived `httpx2.AsyncClient`, the way each sync call goes through `httpx2.get()` and friends, so there is no pool to close and nothing tied to one event loop. To fake the server in tests, patch `get`, `post`, `put`, and `delete` on `httpx2.AsyncClient` alongside the module-level functions
- A user guide page, "Async", covering the twins, logging in once for both, FastAPI, running calls side by side with `asyncio.gather()` and a semaphore, timeouts and errors, connections, and testing. The API reference lists each twin right after its sync function
- A recipe, "Handle a signup form in an async app": the signup form recipe in FastAPI with the `_async` calls. The other recipes, the five task pages, and the tour each say in one line that their calls have async twins, and link to the Async page

#### Changed

- "In your web app" uses the async twins for FastAPI and async views instead of `asyncio.to_thread()`, which it still mentions for sync code of your own. The README, getting started, "I want to…", "How it works", errors, testing, and the agent skill describe the twins, and the README no longer says async is planned
- Request building and response parsing moved out of the public functions into plain helpers in `listmonk.impl` that each sync function and its async twin both call, so the two cannot drift apart. None of the helpers are exported

## v1.0.37

*2026-12-16* · [GitHub](https://github.com/mikeckennedy/listmonk/releases/tag/v1.0.37)

#### Added

- A logo and banner. The README opens with the banner ("The Python client for Listmonk"), and the docs site uses the logo in the navbar and as its favicon, the banner on the home page, and the banner as the link preview image
- The user guide covers `unblock_subscriber()`, the `campaigns()` filters (`query`, `statuses`, `tags`, `include_body`), `campaign_admin_url()`, and `template_by_name()`, and the errors guide lists every call that returns `None` instead of raising, now including `enable_subscriber()`, `disable_subscriber()`, `block_subscriber()`, and `unblock_subscriber()`
- A user guide page, "I want to…", that maps about 35 everyday goals, in an app developer's words, to the call that does each and the guide section that explains it. It sits right after getting started in the Get started section, and the README and getting started link to it
- A user guide page, "In your web app", covering where to connect in Flask, FastAPI, and Django, keeping email failures and slow responses out of the request, several worker processes, health checks, and calling the sync client from async views with `asyncio.to_thread()`, `def` routes, or `BackgroundTasks`. The README, getting started, "How it works", and the agent skill link to it

#### Changed

- The README, which is also the docs home page, is about 80 lines instead of 380. It keeps the opening, adds a short snippet of the whole library in use, and replaces the error-handling section and FAQ with a short summary and links to the matching entries on the errors page. Installation is now a code block above the documentation links, and the seven-scene Jane tour moved unchanged to a new user guide page, "A tour with Jane"
- The user guide sidebar is regrouped into Get started (getting started, I want to…, the tour, web apps), Everyday jobs (subscribers, lists, transactional email, campaigns, templates), Help (errors, testing), and Background (how it works); errors no longer sit in Get started
- Recipes moved out of the user guide into their own Recipes navbar section, one page per recipe with a card index, so each has its own URL. Every recipe page imports what it uses and stands alone, `scripts/build_docs.py` appends the recipes to `llms-full.txt` (Great Docs leaves custom sections out of it), and the old `user-guide/recipes.html` URL redirects there, sending each old `#anchor` to its recipe's new page (the old `.md` URL lists the new pages)
- The docs sources moved from the repo root into `docs-source/` (`great-docs.yml`, `user_guide/`, `skills/listmonk/SKILL.md`, and the new `assets/`), using great-docs' migrate-layout. The published site stays in `docs/`; `scripts/build_docs.py` now builds with `--config docs-source/great-docs.yml` and mirrors `docs-source/_site/`
- The tour follows Jane for real: every scene uses her and, where it can, the lists, templates, and campaign created in earlier scenes, shows the one or two calls that matter with a link to the topic page for the rest, and uses plain sample data (no more "Insane HTML" or "Clickbait"). Its scenes run signup, templates, reset, newsletter, and goodbye, and its `tx` template reads `.Tx.Data` rather than `.Subscriber.FirstName`, which is empty for external sends
- The README's Documentation section points to three places to start (getting started, I want to…, and recipes) instead of seven, and its two notes about contributing are now one
- `llms.txt` lists the user guide pages and the recipes, each with a one-line description, ahead of the API reference, and ends with an Optional section linking `llms-full.txt` and the agent skill. Great Docs lists only the API reference there; `scripts/build_docs.py` adds the rest. Each user guide page now has a frontmatter `description`, which also gives it a better meta description than the cut-off first paragraph
- New sections: the templates guide explains Listmonk's built-in `{{ UnsubscribeURL }}` link (and the blocklisting and `List-Unsubscribe` settings behind it), the lists guide explains what a person sees on a double opt-in list and that single opt-in subscribers get campaigns while still `unconfirmed`, and the subscribers guide covers changing an email to one another subscriber already has (`update_subscriber()` raises, so check first). "I want to…" and the skill gained matching rows and rules
- `scripts/build_docs.py` finishes the site in `docs-source/_site/` before replacing `docs/`, so a failing step can no longer leave a half-finished `docs/` behind, and it stops the build if it cannot find where a guide page starts in `llms-full.txt`
- The home page banner has alt text ("listmonk: the Python client for Listmonk") instead of "Logo"
- The sdist ships only the package and its build files. It no longer includes the docs sources (`docs-source/`), the Great Docs cache, `scripts/`, `dev-docs/`, editor settings, the agent notes (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`), or the requirements files; the wheel was already just the package
- CLAUDE.md documents running ruff and ty from the venv (`ty check --python venv`), the new docs layout, and keeping the README, user guide, skill, and changelog in step with public changes

#### Fixed

- `list_by_id()` (and so `delete_list()`) let other errors escape for unexpected answers: pydantic's own `ValidationError` for an empty list object, an empty or null page of results, or a list missing required fields, and `AttributeError` for a null `data`, none of which `except listmonk.errors.ValidationError` catches. It also returned a different list without complaint if the server answered with one. All of these now raise the library's `ValidationError`, as a page without the requested list already did, and the `delete_list()` docstring no longer says a missing list raises only `httpx2.HTTPStatusError`
- The SSL troubleshooting entries in the README and the error-handling guide said httpx2 validates against the bundled `certifi` CA list. It uses the operating system trust store (through `truststore`), and setting `SSL_CERT_FILE` or `SSL_CERT_DIR` replaces that store rather than adding to it; both entries now say so
- The tour's campaign update example assigned `campaign.lists = [3, 4]`, which works at runtime but contradicts the `list[dict]` annotation and fails type checking. It now uses `[{'id': 3}, {'id': 4}]`
- The docs said or implied that passing `send_at` to `create_campaign()` schedules the campaign (the docstring, the skill's decision table, and the README and campaigns guide examples). It only sets the start time; the campaign stays a draft until it is moved to `CampaignStatuses.scheduled` with `set_campaign_status()`
- The agent skill said bad arguments raise `ValidationError`. They raise `ValueError`; `ValidationError` is for empty or non-JSON responses and for `set_url_base()` and `login()` arguments. The error-handling guide now notes that exception too, and a garbled sentence in the skill's template rule is fixed
- The lists and error-handling guides now name what `list_by_id()` and `delete_list()` raise for a missing list (`ValidationError`, or `httpx2.HTTPStatusError`), and the skill names it for `list_by_id()`
- The campaigns guide assigned `campaign.lists = [1, 2, 5]`, which fails type checking against the `list[dict]` annotation; it now uses `[{'id': ...}]` like the README
- The tour's first example checks `login()`'s return value, as the text says to, and its `create_subscriber()` example no longer passes `attribs={...}`, which is a set holding `Ellipsis`
- The docs site showed Go template syntax with one of its two brace pairs missing, the required campaign template placeholder included, in 13 places across the home page, templates, transactional email, recipes, and errors pages and their `.md` copies. Quarto strips one brace layer from inline code that starts with
