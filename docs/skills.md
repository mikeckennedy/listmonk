# Skills

A skill is a package of structured files that teaches an AI coding agent how to work with a specific tool or framework. Install it in your agent and it will be able to run commands, edit configuration, write content, and troubleshoot problems without step-by-step guidance from you.

▶ Install this skill

**Any agent** -- install with [npx](https://github.com/vercel-labs/skills):

``` bash
npx skills add https://mkennedy.codes/docs/listmonk/
```

**Codex / OpenCode**

``` text
Tell the agent:
Fetch the skill file at https://mkennedy.codes/docs/listmonk/skill.md and follow the instructions.
```

**Manual** -- download the skill file:

``` bash
curl -O https://mkennedy.codes/docs/listmonk/skill.md
```

Or browse the [`SKILL.md`](skill.md) file.

### SKILL.md

``` gd-skills-raw
```

```` markdown
---
name: listmonk
description: >
  Python client for a self-hosted Listmonk email server: subscribers, mailing lists, campaigns, templates, media, and transactional email, built on httpx2 and Pydantic. Use when adding listmonk to a Python app, writing code that calls listmonk.* functions or their awaitable *_async twins, choosing between transactional subscriber modes or campaign status calls, or when a call raises OperationNotAllowedError, httpx2.HTTPStatusError (403 Forbidden, 400 No known subscribers to test), or listmonk.errors.ValidationError.
license: MIT
compatibility: Requires Python >=3.11 and a reachable Listmonk instance with an API user.
---

# listmonk

`listmonk` wraps the subset of the Listmonk REST API that web apps need: subscribe and unsubscribe people, segment them into lists, send transactional email, and create, test, and send campaigns. It is a flat module with module-level auth state, not a client object. Every function that makes a request has an awaitable twin with an `_async` suffix. Failures come back six ways: `listmonk.errors.OperationNotAllowedError` when the client is not configured, `ValueError` for bad arguments and `TypeError` for an argument of the wrong type (both before any request is sent), `listmonk.errors.ListmonkFileNotFoundError` for a missing attachment file, `httpx2.HTTPStatusError` for any 4xx or 5xx response, and `listmonk.errors.ValidationError` for an empty or non-JSON body (and for a bad URL or empty credentials in `set_url_base()` and `login()`). Several calls report failure by returning `False` or `None` instead of raising (see Rules).

## Install

`pip install listmonk` or `uv add listmonk`.

## Use

```python
import listmonk

listmonk.set_url_base('https://listmonk.your.domain')  # scheme required, no /api path; must come first
if not listmonk.login('api_user', 'token'):  # False means rejected OR unreachable; it does not raise
    raise SystemExit('Listmonk login failed')

sub = listmonk.create_subscriber('user@example.com', 'Jane Doe', list_ids={1}, pre_confirm=True)
listmonk.send_transactional_email('user@example.com', template_id=3, template_data={'name': 'Jane'})

# In async code, await the _async twin of any call; set_url_base() has no twin.
sub = await listmonk.subscriber_by_email_async('user@example.com')
```

In a test suite, patch the module-level `httpx2.get`, `httpx2.post`, `httpx2.put`, and `httpx2.delete` with a fake that returns `httpx2.Response` objects; the library calls those verbs directly, so there is no client to inject. The `_async` twins open a short-lived `httpx2.AsyncClient` per call and use its `get`/`post`/`put`/`delete` methods, so patch those four on the class with `async def` fakes too. Set `listmonk.impl.has_logged_in = True` and `listmonk.impl.url_base` in a fixture to skip the login round trip. In CI, keep real credentials out of the suite: the package's own tests run entirely against an in-memory fake.

## Rules

- Call `set_url_base()` then `login()` before anything else. Until a login has succeeded, the other calls raise `OperationNotAllowedError`, except `is_healthy()` and `verify_login()` (which return `False`) and `get_base_url()` and `campaign_admin_url()` (which need only the URL). A second `login()` re-validates the new credentials against the server; it does not short-circuit.
- `login()`, `is_healthy()`, and `verify_login()` return `False` instead of raising when credentials are rejected or the server is unreachable. Check the bool.
- Lookups return `None` when nothing matches: `subscriber_by_email/id/uuid()`, `campaign_by_id()`, `template_by_id()`, `template_by_name()`, and `set_campaign_status()` plus its `start/pause/cancel_campaign()` wrappers for an unknown campaign ID. `delete_subscriber()`, `delete_campaign()`, `delete_template()`, and `test_campaign()` return `False` for an unknown target. `list_by_id()` is the exception: it raises for a missing ID (`ValidationError`, or `httpx2.HTTPStatusError` if the server answers with an error status).
- `confirm_optin()` and `add_subscribers_to_lists()` return `False` on a non-2xx response; they never raise for HTTP errors.
- The HTTP library is `httpx2`, a fork of httpx. Catch `httpx2.HTTPStatusError` and build timeouts with `httpx2.Timeout(timeout=30)`, passed as `timeout_config=` to any call. The default is 10 seconds.
- `subscribers(query_text=...)`, `subscriber_by_email()`, `subscriber_by_uuid()`, and `delete_subscriber(email)` (which looks the email up first) send a server-side SQL filter, so the API user's role needs the `subscribers:sql_query` permission or the server returns 403. `subscriber_by_id()` and `subscribers(list_id=...)` do not need it.
- Templates use Go template syntax (`{{ .Subscriber.Email }}`, `{{ .Tx.Data.key }}`), not Jinja. A campaign template body (`type='campaign'`, or no type) must contain `{{ template "content" . }}`, any spacing inside the braces, or `create_template()` raises `ValueError`; the check runs before anything is sent. `tx` and `campaign_visual` templates are not checked, since a `tx` template is the whole message and has no content slot. `update_template()` does not validate the placeholder.
- `send_transactional_email()` needs a `tx` template ID, not a campaign template. By default the recipient must already be a subscriber. `subscriber_mode='external'` sends to anyone without a lookup; `'fallback'` looks up first and sends anyway if not found. In `external` mode only `{{ .Subscriber.Email }}` is populated; in `'fallback'` mode the same is true for any recipient who is not a subscriber. Pass everything else through `template_data`. Omit `subscriber_mode` and the field is left off the request, which keeps older servers working.
- A single address is sent as `subscriber_email` and a list as `subscriber_emails`. The server rejects a request that carries both, which the one-parameter design makes impossible to express.
- Campaign attachments are two steps: `upload_media()` then `media_ids=[media.id]`. Transactional attachments are inline `Path` objects. `update_campaign()` re-sends the campaign's current media when `media_ids=None`, clears them with `media_ids=[]`, and replaces them with a new list.
- `update_campaign()` cannot change status; Listmonk ignores it on that endpoint. Use `set_campaign_status()` or `start/pause/cancel_campaign()`. A `send_at` already in the past is silently dropped on update, and Listmonk then moves a `scheduled` campaign back to `draft`.
- Creating a campaign does not send it. The order is `campaign_preview_by_id()`, `test_campaign()`, then `start_campaign()`. Test addresses must already be subscribers: when none are known the server answers 400 "No known subscribers to test." and the client raises `httpx2.HTTPStatusError`.
- Pass the `models.CampaignStatuses` enum to `set_campaign_status()`. A string that is not one of its values raises `ValueError` before any request is sent. Valid transitions are draft to scheduled or running, scheduled to draft, running to paused or cancelled, paused to running; anything else is a 400.
- `campaigns(query=...)` is a server-side full-text and substring search over name and subject, not an exact match: `'pb509'` also finds `'pb5090'`. Filter for an exact name yourself; campaign names are not unique. `include_body=False` leaves `body`/`altbody` empty, so re-fetch with `campaign_by_id()` before passing a campaign to `update_campaign()`.
- `template_by_name()` is an exact, case-sensitive match (argument stripped) and raises `ValidationError` listing the IDs when two templates share the name.
- Custom email headers are a list of single-entry dicts, `[{'X-Priority': '1'}]`, never one dict.
- `create_subscriber()` lowercases and strips the email and always creates the subscriber as `enabled`. `update_subscriber()` sends the whole record, recomputes list membership as existing minus `remove_from_lists` plus `add_to_lists`, confirms `unconfirmed` subscriptions but leaves `unsubscribed` ones unsubscribed (even for lists in `add_to_lists`), and keeps the subscriber's current status unless you pass `status=`.
- Emails are unique. `create_subscriber()` with a known email raises `httpx2.HTTPStatusError` (409), so look the person up first. Changing `sub.email` to an address another subscriber has makes `update_subscriber()` raise `httpx2.HTTPStatusError` (a 500 on current Listmonk), so first check that `subscriber_by_email(new_email)` is `None` or the same subscriber.
- Every function that makes a request has an awaitable twin named `<name>_async` with the same parameters, return value, and errors (`await listmonk.subscriber_by_email_async(email)`). Only `set_url_base()`, `get_base_url()`, and `campaign_admin_url()` have no twin; they make no request. The sync functions block until Listmonk answers or a timeout trips (10 seconds by default), so in an `async def` view always use the `_async` twin, never the sync function. The twins share the module-level login state, so one `login()` or `login_async()` serves both. Use `asyncio.gather()` for independent calls, with a semaphore to cap concurrency on bulk sends.
- Auth is module-level global state: one Listmonk instance per process, and credential changes are not thread-safe.

## Decision table

| Need | Use |
| ---- | --- |
| Look up one subscriber | `subscriber_by_email(email)`, `subscriber_by_id(id)`, `subscriber_by_uuid(uuid)` |
| Filter subscribers by a custom attribute | `subscribers(query_text="subscribers.attribs->>'city' = 'Portland'")` |
| Unsubscribe from one list only | `add_subscribers_to_lists([sub.id], [list_id], status='unsubscribed')`, not `remove_from_lists` (which deletes the membership and the record that they left) |
| Unsubscribe but keep the record | `block_subscriber(sub)`; `disable_subscriber(sub)` to pause instead |
| Unsubscribe link in a campaign | `{{ UnsubscribeURL }}` in the campaign template (Listmonk's own page; campaign templates only) |
| Erase a subscriber | `delete_subscriber(email)` or `delete_subscriber(overriding_subscriber_id=id)` |
| Put existing subscribers on lists in bulk | `add_subscribers_to_lists([ids], [list_ids])` |
| Confirm a double opt-in from your own form | `confirm_optin(sub.uuid, lst.uuid)` |
| Send a one-off email to a subscriber | `send_transactional_email(email, tx_template_id, template_data={...})` |
| Email someone who is not a subscriber | `send_transactional_email(email, tx_template_id, subscriber_mode='external', template_data={...})` |
| One transactional email to several people | `send_transactional_email(['a@x.com', 'b@x.com'], tx_template_id)` |
| Attach a file to a campaign | `upload_media(path)` then `create_campaign(..., media_ids=[media.id])` |
| Schedule a campaign | `create_campaign(..., send_at=datetime.now() + timedelta(hours=1))`, then `set_campaign_status(id, CampaignStatuses.scheduled)`; `send_at` alone leaves it a draft |
| Find draft campaigns without downloading bodies | `campaigns(statuses=[CampaignStatuses.draft], include_body=False)` |
| Find a campaign by exact name | `[c for c in campaigns(query=name, include_body=False) if c.name == name]` |
| Link someone to a campaign in the admin | `campaign_admin_url(campaign_id)` (no login needed) |
| Send a test copy to yourself | `test_campaign(campaign_id, ['you@example.com'])` |
| Send a draft campaign | `start_campaign(campaign_id)` |
| Stop a sending campaign | `pause_campaign(id)` to resume later, `cancel_campaign(id)` for good |
| Slow or self-hosted server | `timeout_config=httpx2.Timeout(timeout=60)` on any call |
| Corporate CA on the server | `SSL_CERT_FILE=/path/ca.pem` or `SSL_CERT_DIR=` in the environment |
| Call from an async view or task | `await fn_async(...)`, e.g. `await listmonk.lists_async()`; never the sync function |
| Several independent calls at once | `await asyncio.gather(listmonk.lists_async(), listmonk.templates_async())` |

## API

- `set_url_base(url) -> None`, `get_base_url() -> str | None`. Raises `ValidationError` without an http(s) scheme.
- `login(user_name, pw, timeout_config=None) -> bool`, `verify_login() -> bool`, `is_healthy() -> bool`. Never raise on bad credentials.
- `lists() -> list[MailingList]`, `list_by_id(list_id) -> MailingList`, `create_list(list_name, list_type='public', optin='single', tags=None, description=None)`, `update_list(list_id, list_name=None, list_type=None, status=None, optin=None, tags=None, description=None)`, `delete_list(list_id) -> bool`. Only the fields you pass to `update_list()` change.
- `subscribers(query_text=None, list_id=None) -> list[Subscriber]` (pages through 500 at a time), `subscriber_by_email(email)`, `subscriber_by_id(id)`, `subscriber_by_uuid(uuid)` -> `Subscriber | None`.
- `create_subscriber(email, name=None, list_ids=None, pre_confirm=False, attribs=None) -> Subscriber`. A duplicate email is an HTTP 409 from the server.
- `update_subscriber(sub, add_to_lists=None, remove_from_lists=None, status=None) -> Subscriber | None`, plus `enable_subscriber(sub)`, `disable_subscriber(sub)`, `block_subscriber(sub)`, `unblock_subscriber(sub, list_ids=None)`. `update_subscriber()` confirms any `unconfirmed` subscriptions (even on an attribute-only update) but leaves `unsubscribed` ones alone. A block unsubscribes every list, so `enable_subscriber()` alone does not undo it: use `unblock_subscriber()`, which also confirms the lists. `add_subscribers_to_lists(ids, list_ids, status='confirmed')` resubscribes existing rows, unsubscribed ones included, so filter out people who left a list before a bulk add. Mutate the model, pass it back, use the returned fresh copy.
- `add_subscribers_to_lists(subscriber_ids, list_ids, status='confirmed') -> bool`, `confirm_optin(subscriber_uuid, list_uuid) -> bool`, `delete_subscriber(email=None, overriding_subscriber_id=None) -> bool`.
- `send_transactional_email(subscriber_email: str | list[str], template_id, from_email=None, template_data=None, messenger_channel='email', content_type='markdown', altbody=None, attachments=None, email_headers=None, subscriber_mode=None) -> bool`. Raises `ListmonkFileNotFoundError` for a missing attachment.
- `upload_media(file: Path | bytes, filename=None) -> Media`. `filename` is required for bytes. A default server only accepts image extensions.
- `campaigns(timeout_config=None, *, query=None, statuses=None, tags=None, include_body=True) -> list[Campaign]`, `campaign_by_id(id) -> Campaign | None`, `campaign_admin_url(campaign_id) -> str`, `campaign_preview_by_id(id) -> CampaignPreview`, `create_campaign(name, subject, list_ids={1}, from_email=None, campaign_type=None, content_type=None, body=None, alt_body=None, send_at=None, messenger=None, template_id=None, tags=None, headers=None, media_ids=None) -> Campaign`, `update_campaign(campaign, media_ids=None) -> Campaign | None`, `delete_campaign(id) -> bool`. `template_id=None` means the server's default template.
- `test_campaign(campaign_id, emails) -> bool`, `set_campaign_status(campaign_id, status: CampaignStatuses) -> Campaign | None`, `start_campaign(id)`, `pause_campaign(id)`, `cancel_campaign(id)`.
- `templates() -> list[Template]`, `template_by_id(id) -> Template | None`, `template_by_name(name) -> Template | None`, `template_preview_by_id(id) -> TemplatePreview`, `create_template(name, body, type=None, is_default=None, subject=None) -> Template` (`type` is `'campaign'` or `'tx'`), `update_template(template) -> Template | None` (does not touch `is_default`), `set_default_template(id) -> bool`, `delete_template(id) -> bool`.
- Async: `<name>_async(...)`, a coroutine with the same signature, for every function above except `set_url_base`, `get_base_url`, and `campaign_admin_url`.
- `models`: `MailingList`, `Subscriber`, `Campaign`, `Template`, `Media`, the enums `SubscriberStatuses` and `CampaignStatuses`, and the request payloads `CreateSubscriberModel`, `CreateCampaignModel`, `UpdateCampaignModel`, `CreateTemplateModel`. `errors`: `ValidationError`, `OperationNotAllowedError` (a `ValidationError` subclass), `ListmonkFileNotFoundError` (a `FileNotFoundError` subclass).

## Reading a failure

```text
httpx2.HTTPStatusError: Client error '403 Forbidden' for url 'https://lm.example/api/subscribers?page=1&per_page=100&query=LOWER%28subscribers.email%29%3D%27jo%40x.com%27'
```

The `query=` in the URL means a SQL-filtered lookup, so the 403 is the missing `subscribers:sql_query` permission on the API user's role, not a bad password (a bad password makes `login()` return `False` earlier). Fix order: confirm `login()` returned `True`, then fix the role in Listmonk's Users and Roles screen, then retry. `OperationNotAllowedError: URL Base must be set to proceed.` or `You must login before proceeding.` means the configuration calls were skipped or ran in another process.

## Resources

- Documentation: <https://mkennedy.codes/docs/listmonk/>
- API reference: <https://mkennedy.codes/docs/listmonk/reference/> (append `.md` instead of `.html` to any page for plain Markdown)
- User guide: <https://mkennedy.codes/docs/listmonk/user-guide/getting-started.html> (getting started, I want to… goal index, a tour, web apps, async, subscribers, lists, transactional email, campaigns, templates, testing, how it works)
- In your web app (Flask, FastAPI, Django, async views): <https://mkennedy.codes/docs/listmonk/user-guide/web-apps.html>
- Async (the `_async` twins, FastAPI, running calls side by side, testing): <https://mkennedy.codes/docs/listmonk/user-guide/async.html>
- I want to… (goals mapped to calls): <https://mkennedy.codes/docs/listmonk/user-guide/i-want-to.html>
- Errors and troubleshooting: <https://mkennedy.codes/docs/listmonk/user-guide/error-handling.html>
- Recipes, one page each (signup form, async signup form in FastAPI, unsubscribe link, receipt with PDF, password reset, user sync, newsletter, health check): <https://mkennedy.codes/docs/listmonk/recipes/>
- llms.txt: <https://mkennedy.codes/docs/listmonk/llms.txt>
- llms-full.txt: <https://mkennedy.codes/docs/listmonk/llms-full.txt>
- Source: <https://github.com/mikeckennedy/listmonk>
- Listmonk server API docs: <https://listmonk.app/docs/apis/apis/>
````
