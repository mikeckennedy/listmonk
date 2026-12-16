# Async

Every function that talks to Listmonk has an async twin with the same name plus `_async`. It takes the same arguments, returns the same models, and raises the same errors. The only difference is that you `await` it, so the event loop keeps serving other requests while Listmonk answers.

``` python
import listmonk

listmonk.set_url_base('https://listmonk.your.domain')
if not await listmonk.login_async('api_user', 'token-from-listmonk'):
    raise SystemExit('Listmonk rejected the credentials or is unreachable.')

jane = await listmonk.create_subscriber_async('jane@example.com', 'Jane Doe', list_ids={7}, pre_confirm=True)
await listmonk.send_transactional_email_async('jane@example.com', template_id=3, template_data={'reset_code': 'abc123'})
await listmonk.block_subscriber_async(jane)
```

## The twins

The rule has no exceptions among the calls that make a request: [subscribers()](../reference/subscribers.md#listmonk.subscribers) has [subscribers_async()](../reference/subscribers_async.md#listmonk.subscribers_async), [update_campaign()](../reference/update_campaign.md#listmonk.update_campaign) has [update_campaign_async()](../reference/update_campaign_async.md#listmonk.update_campaign_async), [is_healthy()](../reference/is_healthy.md#listmonk.is_healthy) has [is_healthy_async()](../reference/is_healthy_async.md#listmonk.is_healthy_async), and so on through the [API reference](../reference/index.md), where each twin sits next to its sync function with the full documentation of its own.

Three functions have no twin, because they never make a request and there is nothing to wait for:

| Function | What it does |
|----|----|
| `set_url_base(url)` | Stores the server address |
| [get_base_url()](../reference/get_base_url.md#listmonk.get_base_url) | Returns it |
| `campaign_admin_url(campaign_id)` | Builds a link to the campaign in the Listmonk admin |

Call those directly from async code; they return immediately.

## One login for both

The sync and async functions share the client's state: one base URL, one set of credentials, one logged-in flag. Log in with either [login()](../reference/login.md#listmonk.login) or [login_async()](../reference/login_async.md#listmonk.login_async) and both halves of the API are ready. An app can log in with [login_async()](../reference/login_async.md#listmonk.login_async) in its startup handler and still call the sync functions from a background thread, or the other way round.

That shared state is described in [How it works](how-it-works.md#one-module-one-instance), and its rule carries over unchanged: configure once at startup, then leave it alone. Calling [login_async()](../reference/login_async.md#listmonk.login_async) again while other tasks are mid-request changes the credentials under them.

## In a FastAPI app

Log in from the lifespan handler, then await the twins in your views:

``` python
import os
from contextlib import asynccontextmanager

import httpx2
import listmonk
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    listmonk.set_url_base(os.environ['LISTMONK_URL'])
    await listmonk.login_async(os.environ['LISTMONK_USER'], os.environ['LISTMONK_TOKEN'])
    yield


app = FastAPI(lifespan=lifespan)


@app.get('/account/newsletter')
async def newsletter_status(email: str):
    sub = await listmonk.subscriber_by_email_async(email, timeout_config=httpx2.Timeout(timeout=5))
    return {'found': sub is not None}
```

The same pattern works in Starlette, Quart, Litestar, and async Django views: log in once when the app starts, await the `_async` functions in handlers. For a complete example to copy, see the recipe [Handle a signup form in an async app](../recipes/signup-form-async.md). [In your web app](web-apps.md) covers the rest of the wiring (where to keep the calls, failed logins at startup, sending email without making the visitor wait, health checks), and its FastAPI section shows the async version of each piece.

## Running calls side by side

Async pays off most when you have several independent calls to make. Start them together with `asyncio.gather()` and the total wait is the slowest call, not the sum of all of them:

``` python
import asyncio

import listmonk

all_lists, all_templates, drafts = await asyncio.gather(
    listmonk.lists_async(),
    listmonk.templates_async(),
    listmonk.campaigns_async(statuses=[listmonk.models.CampaignStatuses.draft], include_body=False),
)
```

For a large batch, such as a transactional email to each of a few thousand people, cap how many requests are in flight at once. Listmonk is one server, often a small one, and a thousand simultaneous requests will make it slower, not faster:

``` python
import asyncio

import listmonk

limit = asyncio.Semaphore(10)


async def send_receipt(email: str, order_id: str) -> bool:
    async with limit:
        return await listmonk.send_transactional_email_async(
            email, template_id=5, subscriber_mode='external', template_data={'order_id': order_id}
        )


results = await asyncio.gather(*(send_receipt(email, order_id) for email, order_id in orders))
```

By default `asyncio.gather()` raises the first exception it meets, and the remaining calls keep running without anyone watching their results. Pass `return_exceptions=True` to collect every outcome, then check which items in the result are exceptions.

## Timeouts and errors

Nothing changes here. Every twin accepts `timeout_config=httpx2.Timeout(...)` with the same 10-second default, and raises exactly what its sync function raises: [OperationNotAllowedError](../reference/errors.OperationNotAllowedError.md#listmonk.errors.OperationNotAllowedError) before a login, `ValueError` and `TypeError` for bad arguments before any request is sent, `httpx2.HTTPStatusError` for an error status, and [listmonk.errors.ValidationError](../reference/errors.ValidationError.md#listmonk.errors.ValidationError) for a body that is not JSON. The twins that return `False` or `None` instead of raising do so in the same cases. [Errors and troubleshooting](error-handling.md) applies to both halves of the API.

You can also bound a whole group of calls from the outside with `asyncio.timeout()` (Python 3.11 and later) or `asyncio.wait_for()`. Cancelling an `_async` call cancels its request cleanly.

## Connections

Each async call opens its own short-lived `httpx2.AsyncClient`, sends one request, and closes it, the same way each sync call goes through `httpx2.get()` and friends. There is no connection pool to create, configure, or close, and no client tied to one event loop, so the twins work the same under a long-running server, under repeated `asyncio.run()` calls in a script, and in a test suite that starts a fresh loop for every test.

The trade-off is the one described in [How it works](how-it-works.md#every-call-is-a-fresh-request): each call pays for its own connection. That is unnoticeable for a few calls per request; for bulk work, prefer the batch calls ([add_subscribers_to_lists()](../reference/add_subscribers_to_lists.md#listmonk.add_subscribers_to_lists) takes many IDs) and the bulk reads ([subscribers()](../reference/subscribers.md#listmonk.subscribers) rather than one lookup per person).

## Testing async code

The sync functions send their requests through `httpx2.get`, `httpx2.post`, `httpx2.put`, and `httpx2.delete`. The twins send theirs through the methods of the same names on `httpx2.AsyncClient`. Patch both sets and one fake server answers either half of the API. [Testing your integration](testing.md#faking-the-async-calls) shows the four extra lines.

## Still using asyncio.to_thread()?

Before the twins existed, the way to call the client from async code was `await asyncio.to_thread(listmonk.subscriber_by_email, email)`. That still works, so existing code does not need to change, but each call ties up a worker thread for as long as Listmonk takes to answer. Moving to `await listmonk.subscriber_by_email_async(email)` frees the thread and drops the wrapper.
