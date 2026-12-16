# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python client library for the Listmonk email platform. The library provides a simplified interface to the Listmonk API, focusing on subscriber management, campaign operations, template handling, media uploads, and transactional emails.

### Architecture

- **`listmonk/__init__.py`**: Main module entry point with public API exports
- **`listmonk/impl/__init__.py`**: Core implementation containing all API functions
- **`listmonk/models/__init__.py`**: Pydantic models for request/response data
- **`listmonk/urls.py`**: API endpoint URL constants
- **`listmonk/errors/__init__.py`**: Custom exception classes
- **`tests/`**: Behavior tests against an in-memory fake of the Listmonk API (see Testing below)
- **`docs-source/`**: Docs site sources: `great-docs.yml`, `user_guide/`, `recipes/` (one page per recipe, shown under their own Recipes navbar item), `redirects/` (plain HTML redirect pages that `build_docs.py` copies over the built site so moved pages keep their old URLs), the hand-written agent skill at `skills/listmonk/SKILL.md`, and `assets/` (logo and banner)
- **`docs/`**: The generated, committed docs site; never edit by hand
- **`scripts/`**: `build_docs.py` builds the docs into `docs/`; `serve_docs.py` previews them under the production subpath

The library uses a simple global state pattern for authentication (username/password stored globally) and builds on httpx2 for HTTP operations and Pydantic for data validation.

## Development Commands

Run the tools from the project venv. The global `ruff` and `ty` on this machine can be different versions, and a `ty` run outside the venv cannot see pydantic, httpx2, or pytest, so it reports false errors.

### Linting and Code Quality

```bash
./venv/bin/ruff check
./venv/bin/ruff format
```

### Type Checking — ty is authoritative

```bash
ty check --python venv
```

`ty check --python venv` must report **zero** diagnostics, and `tests/test_type_check.py` fails the suite if it doesn't (it skips when ty isn't installed). Configuration is in `ty.toml`. The `dev` extra sets a floor (`ty>=0.0.65`) rather than a pin: ty is pre-1.0, so an upgrade can surface new diagnostics — treat those as findings to fix rather than something to avoid by freezing the version.

Fix diagnostics properly: never widen to `Any`, drop an annotation, or blanket-ignore a file to silence one. A `# ty: ignore[rule]` is acceptable only for a confirmed checker limitation or a deliberate wrong-type test, must name the specific rule, and must carry a one-line justification. Stale suppressions are errors here (both `# type: ignore` and `# ty: ignore`), so a suppression that stops applying gets flagged rather than quietly covering the next problem. ty is checked against Python 3.11, the floor of the supported range, not the newer interpreter in `venv/`.

### Running the Example Client

```bash
python example_client/client.py
```

### Rebuilding the Docs Site

```bash
GH_TOKEN=$(gh auth token) ./venv/bin/python scripts/build_docs.py
```

The changelog page comes from the GitHub releases API. Without a token, great-docs calls it anonymously, and after a few builds the rate limit makes it publish a stale or incomplete changelog (the build log says "GitHub API rate limit reached").

The committed `docs/` directory is a generated static site built from docstrings by great-docs (installed via the `dev` extra: `pip install -e .[dev]`). The docs sources (`great-docs.yml`, `user_guide/`, `recipes/`, `skills/`, `assets/`) live in `docs-source/`; the script runs `great-docs build --config docs-source/great-docs.yml` (great-docs does not find `docs-source/` on its own, so pass `--config` when running it by hand) and mirrors the `docs-source/_site/` output into `docs/`. Before mirroring, it finishes the site in `_site/`, so a failing finishing step leaves `docs/` untouched. In `llms-full.txt` it undoes the three-brace escape described below, gives every guide page its title, appends the recipes, which Great Docs leaves out, and makes every relative link absolute. In `llms.txt` it lists the guide pages and recipes (each needs a frontmatter `description`). It also restores the braces Quarto strips on the Skills page. After mirroring, it copies the redirect pages from `docs-source/redirects/`. Rebuild whenever a public docstring or signature changes, and whenever `README.md` (it is the docs home page), the user guide, the recipes, the skill, or the assets change. Never hand-edit files under `docs/` — fix the source docstrings or the files in `docs-source/` instead. Use `scripts/serve_docs.py` to preview the site locally.

**Formatting code blocks.** `ruff format --check` covers the generated `docs/**/*.md` pages (all but `docs/reference/`, whose signatures great-docs writes with double quotes), and their code blocks come from `docs-source/` and `README.md`. If it flags one, fix the code block in the source, not the generated file: a rebuild overwrites `docs/`. ruff formats Markdown but not `.qmd`, so to format a `.qmd` page, copy it to a `.md` file, run `./venv/bin/ruff format --config ruff.toml` on the copy, and copy it back.

**Go template braces in inline code.** Quarto strips one brace layer from any inline code span that starts with `{{`, so `` `{{ template "content" . }}` `` renders as `{ template "content" . }` on the site and in its `.md` pages. In `docs-source/` `.qmd` files write inline Go template syntax with three braces, `` `{{{ .Tx.Data.key }}}` ``, which renders as two. `README.md` is also read on GitHub and PyPI, so there use `<code>{{ template &quot;content&quot; . }}</code>` instead (the `&quot;` keeps Quarto from curling the quotes). Ordinary fenced code blocks, spans that don't start with `{{`, and spans containing `<` are unaffected. The Skills page is the exception: Great Docs shows `SKILL.md` there inside a code block and Quarto still strips the braces, so `build_docs.py` puts the skill's spans back on that page after the build. Leave `SKILL.md` with plain double braces: agents read it verbatim. The changelog page is built from the GitHub release notes, which GitHub also displays, so write release notes like the README: `<code>{{ .Tx.Data.key }}</code>`, with `&quot;` for quotes. Never let `{{` touch a `<` anywhere in these sources or the release notes, as in `<code>{{</code>`: `{{<` opens a Quarto shortcode, and the unclosed shortcode breaks raw HTML across the whole page, navbar included (the version badge and GitHub widget show up as escaped markup). Write a bare pair of braces as `&#x7B;&#x7B;`, not `&#123;&#123;`: the changelog turns `#123` into a link to issue 123. After a rebuild, `grep -rlE '[^{]\{ ?(\.Subscriber|\.Tx|template ")' docs` should list nothing; it catches stripped braces both in `<code>` spans and inside code blocks.

## Code Style and Conventions

- **Line length**: 120 characters (configured in ruff.toml)
- **Quote style**: Single quotes
- **Python version**: Supports 3.11+ (classifiers through 3.15). ruff's `target-version` is 3.13, which is harmless with only the `E`, `F`, and `I` rules enabled; lower it to 3.11 before enabling `UP` rules, or they will suggest syntax 3.11 cannot run
- **Dependencies**: httpx2, pydantic
- **Import organization**: Group imports by stdlib, third-party, local with proper spacing (enforced by ruff `"I"` rule)

### Key Patterns

1. **Global State Management**: Authentication credentials are stored in module-level variables
2. **Pydantic Models**: All API data structures use Pydantic BaseModel for validation
3. **Error Handling**: Custom exceptions in `listmonk.errors`: `ValidationError`, `OperationNotAllowedError`, and `ListmonkFileNotFoundError`
4. **URL Constants**: All API endpoints defined in `urls.py` with format string placeholders
5. **Optional Timeouts**: All network operations accept optional `httpx2.Timeout` configuration
6. **Code Organization**: Functions in `impl/__init__.py` are grouped with `# region` / `# endregion` comments
7. **Multipart Uploads**: Media uploads and transactional email attachments use httpx2 multipart form-data encoding
8. **Typed Package**: The package ships `py.typed`, so public annotations are contractual for downstream type checkers

### Function Naming Convention

- Functions follow snake_case
- Functions that fetch single items: `{resource}_by_{identifier}` (e.g., `subscriber_by_email`)
- Functions that fetch collections: `{resources}` (e.g., `subscribers`, `campaigns`)
- CRUD operations: `create_{resource}`, `update_{resource}`, `delete_{resource}`

### Keeping the Docs in Step

When you add or change public behavior, update every place that describes it in the same change: the docstring, `README.md`, the matching page in `docs-source/user_guide/` (and any recipe in `docs-source/recipes/` that uses it), the agent skill at `docs-source/skills/listmonk/SKILL.md`, and `change-log.md`. Then rebuild the docs site.

## Package Reference Guides

The `dev-docs/package-guides/` directory (from [python-package-guides-for-agents](https://github.com/mikeckennedy/python-package-guides-for-agents)) contains detailed API reference docs for key dependencies and the Listmonk server API (`listmonk_reference.md`). Consult these when working with httpx2 (the `httpx_reference` guide still documents the near-identical httpx 0.28 API), Pydantic, or the Listmonk REST API rather than relying solely on training data.

## Testing and Examples

### Unit Tests

```bash
./venv/bin/python -m pytest
```

Tests live in `tests/` and exercise the public API end to end against an in-memory fake of the Listmonk HTTP API — no server or network needed. `tests/conftest.py` provides the `fake_server` fixture (patches the httpx2 verbs, returns real `httpx2.Response` objects, and records every request for assertions) and the `logged_in` fixture (puts the module-level auth state into a logged-in condition). Canned response payloads come from `tests/factories.py`. When adding or changing a public function, add a behavior-level test: register the canned server response, call the public function, and assert on the return value and/or the recorded outbound request.

### Integration Example

The `example_client/client.py` serves as both documentation and integration testing, demonstrating all major API operations against a real Listmonk instance.
