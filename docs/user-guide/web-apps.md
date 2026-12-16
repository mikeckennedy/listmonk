# In your web app

This page shows where the Listmonk calls go in a Flask, FastAPI, or Django app: logging in once at startup, sending email from a view without making the visitor wait on it, and keeping a slow or unreachable mail server from taking your app down with it.

The one thing to know before you start: each function comes in two forms. [listmonk.send_transactional_email()](../reference/send_transactional_email.md#listmonk.send_transactional_email) blocks until Listmonk answers or a timeout trips (10 seconds by default), which is ordinary in a Flask or Django view. Its [async twin](async.md), [listmonk.send_transactional_email_async()](../reference/send_transactional_email_async.md#listmonk.send_transactional_email_async), is awaited instead, and that is the one to use in an `async def` view, where a blocking call would stall every other request on that worker. The same goes for every other call that talks to Listmonk; see [below](#call-it-from-async-views).

## Give Listmonk one home in your app

Put the Listmonk wiring in one module of your own. Views then call `mail.send_welcome(...)` rather than reaching for `listmonk.*` directly, and there is one place to decide what happens when the mail server is down.

``` python
# mail.py: the one place the app talks to Listmonk
import logging
import os

import httpx2
import listmonk
from listmonk.errors import OperationNotAllowedError, ValidationError

log = logging.getLogger(__name__)

NEWSLETTER = 7
WELCOME_TEMPLATE = 3  # a 'tx' template


def connect() -> bool:
    listmonk.set_url_base(os.environ['LISTMONK_URL'])
    ok = listmonk.login(os.environ['LISTMONK_USER'], os.environ['LISTMONK_TOKEN'])
    if not ok:
        log.warning('Listmonk rejected the credentials or is unreachable; email is off until connect() succeeds.')
    return ok


def send_welcome(email: str, name: str) -> bool:
    try:
        return listmonk.send_transactional_email(
            email,
            WELCOME_TEMPLATE,
            subscriber_mode='external',
            template_data={'name': name},
            content_type='html',
            timeout_config=httpx2.Timeout(timeout=5),
        )
    except OperationNotAllowedError:
        log.warning('Listmonk is not connected; welcome email not sent.')
    except (httpx2.HTTPError, ValidationError):
        log.exception('Welcome email failed.')
    return False
```

A few choices in there are worth copying.

**Credentials come from the environment.** Use the API user's token from [Getting started](getting-started.md#create-an-api-user), never your own admin password, and keep it out of source control.

**A failed login is logged, not raised.** [login()](../reference/login.md#listmonk.login) returns `False` when Listmonk is down or rejects the credentials. Raising there would stop your whole app from booting because the mail server is having a bad morning. Whether that is right depends on the app: if email is the product, fail fast instead. Either way, check the bool. Configuration mistakes still raise, and should: a missing environment variable is a `KeyError`, and an empty or scheme-less URL or an empty username or token is a [ValidationError](../reference/errors.ValidationError.md#listmonk.errors.ValidationError), so a broken deploy fails at startup rather than quietly sending nothing.

**Email failures don't fail the request.** `httpx2.HTTPError` covers both an error status from the server and a timeout or refused connection. Catching it in `send_welcome()` means a signup still succeeds when the welcome email cannot go out. The [OperationNotAllowedError](../reference/errors.OperationNotAllowedError.md#listmonk.errors.OperationNotAllowedError) branch is what you hit if the startup `connect()` failed: the client stays unconfigured until `connect()` is called again and succeeds. Restarting the app does that. If you would rather retry from the running app, do it from one place, such as a single scheduled job, since login state is shared by every thread, and note that a retry made while Listmonk is still down leaves email off until the next one succeeds.

**Timeouts are short in the request path.** The default is 10 seconds. A visitor waiting on a signup page should not wait that long for a welcome email, so pass a shorter `timeout_config` on calls a request depends on.

## Flask

Flask views are synchronous, so call the client directly. Connect once where you build the app:

``` python
from flask import Flask, request

import mail


def create_app() -> Flask:
    app = Flask(__name__)
    mail.connect()

    @app.post('/signup')
    def signup():
        email, name = request.form['email'], request.form['name']
        save_user(email, name)
        mail.send_welcome(email, name)
        return {'ok': True}

    return app
```

The welcome email adds one round trip to Listmonk to the signup request. That is usually fine. If it is not, hand the call to a task queue and let the request return straight away.

## FastAPI

In an async app, write the `mail` module with the [async twins](async.md). Everything about it stays the same except the `async def` and the `await`:

``` python
# mail.py, for an async app
import logging
import os

import httpx2
import listmonk
from listmonk.errors import OperationNotAllowedError, ValidationError

log = logging.getLogger(__name__)

NEWSLETTER = 7
WELCOME_TEMPLATE = 3  # a 'tx' template


async def connect() -> bool:
    listmonk.set_url_base(os.environ['LISTMONK_URL'])
    ok = await listmonk.login_async(os.environ['LISTMONK_USER'], os.environ['LISTMONK_TOKEN'])
    if not ok:
        log.warning('Listmonk rejected the credentials or is unreachable; email is off until connect() succeeds.')
    return ok


async def send_welcome(email: str, name: str) -> bool:
    try:
        return await listmonk.send_transactional_email_async(
            email,
            WELCOME_TEMPLATE,
            subscriber_mode='external',
            template_data={'name': name},
            content_type='html',
            timeout_config=httpx2.Timeout(timeout=5),
        )
    except OperationNotAllowedError:
        log.warning('Listmonk is not connected; welcome email not sent.')
    except (httpx2.HTTPError, ValidationError):
        log.exception('Welcome email failed.')
    return False
```

[set_url_base()](../reference/set_url_base.md#listmonk.set_url_base) has no twin because it makes no request. Connect in the lifespan handler, which runs once per worker before the first request:

``` python
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI
from pydantic import BaseModel

import mail


@asynccontextmanager
async def lifespan(app: FastAPI):
    await mail.connect()
    yield


app = FastAPI(lifespan=lifespan)


class Signup(BaseModel):
    email: str
    name: str


@app.post('/signup')
async def signup(form: Signup, background: BackgroundTasks):
    await save_user(form.email, form.name)
    background.add_task(mail.send_welcome, form.email, form.name)
    return {'ok': True}
```

`BackgroundTasks` suits email well: the response goes out first, then FastAPI awaits `send_welcome()` on the event loop. The visitor never waits on Listmonk at all.

## Call it from async views

When an async view needs the answer from Listmonk, not just to fire off an email, await the `_async` twin of the call. The event loop keeps serving other requests while Listmonk answers:

``` python
import listmonk

import mail


@app.get('/account/newsletter')
async def newsletter_status(email: str):
    sub = await listmonk.subscriber_by_email_async(email)
    on_list = (
        sub is not None
        and sub.status == 'enabled'
        and any(lst['id'] == mail.NEWSLETTER and lst.get('subscription_status') != 'unsubscribed' for lst in sub.lists)
    )
    return {'subscribed': on_list}
```

Someone who unsubscribed keeps their row in `sub.lists`, marked `unsubscribed`, and a blocked subscriber is no longer `enabled`, which is why the check looks at both.

The twins work in any async framework: FastAPI, Starlette, Quart, Litestar, or an async Django view. [Async](async.md) lists them and covers running several calls side by side.

A health endpoint is the same one-liner, awaited:

``` python
import httpx2


@app.get('/health/mail')
async def mail_health():
    return {'listmonk': await listmonk.is_healthy_async(timeout_config=httpx2.Timeout(timeout=3))}
```

If you have sync code of your own that calls `listmonk`, such as the sync `mail` module from the top of this page, `await asyncio.to_thread(mail.send_welcome, email, name)` runs it on a worker thread without blocking the loop. In FastAPI, a route declared with plain `def` instead of `async def` runs in the threadpool too, so the sync functions are fine inside it.

> **Warning: Never call the sync functions directly in an `async def` view**
>
> It works, which is what makes it easy to miss. Each sync call blocks the event loop, so every other request on that worker waits until Listmonk answers. With Listmonk unreachable, that can be the full 10-second timeout or more per call, per worker. Use the `_async` twin, `asyncio.to_thread()`, a `def` route, or a background task.

## Django

Connect in your app's `AppConfig.ready()`, which Django calls once per process after the app registry loads:

``` python
# myapp/apps.py
from django.apps import AppConfig


class MyAppConfig(AppConfig):
    name = 'myapp'

    def ready(self):
        from myapp import mail

        mail.connect()
```

Two things to know about `ready()`. It runs for every `manage.py` command, including `migrate` and `shell`, so those make one call to Listmonk too; because `connect()` logs a failed login rather than raising, a down mail server will not block a migration. A missing `LISTMONK_URL` will, since `connect()` raises `KeyError` for it; use `os.environ.get()` there if your management commands run without the mail settings. And under `runserver` the autoreloader runs it in two processes, which is harmless.

Ordinary Django views are synchronous, so call `mail.send_welcome(...)` or `listmonk.*` directly, as in Flask. In an `async def` Django view, await the `_async` twins exactly as in the [async section](#call-it-from-async-views). A Django project usually has both kinds of view, and both kinds of call share one login, so connecting once in `ready()` with the sync `connect()` covers the async views as well.

## Several workers, several threads

The client's state lives in module-level variables, one copy per process. Gunicorn, uvicorn, and the other servers start several worker processes, and each one imports your app and runs its own startup, so each logs in on its own. Nothing extra to do, as long as `connect()` runs at app creation rather than in some one-off script.

With Gunicorn's `--preload`, the app is built once in the parent process and then forked, and the workers inherit the logged-in state. That is safe too: the client keeps no open connections to carry across a fork, since [every call is a fresh request](how-it-works.md#every-call-is-a-fresh-request).

Threads share that one copy. Configure before the server starts its threads and leave it alone afterwards; reading it from many threads at once is fine, changing it from several at once is not. See [How it works](how-it-works.md#one-module-one-instance).

## A health check

A readiness probe should answer fast and never raise. [is_healthy()](../reference/is_healthy.md#listmonk.is_healthy) returns `False` for an unreachable server, rejected credentials, or a client that never connected, so it is safe to call as-is, with a short timeout:

``` python
def listmonk_ok() -> bool:
    return listmonk.is_healthy(timeout_config=httpx2.Timeout(timeout=3))
```

In async code, `await listmonk.is_healthy_async(...)` behaves the same way.

Decide whether Listmonk being down should fail your app's readiness. If email is a side feature, report it on a separate endpoint (like `/health/mail` above) so a mail outage does not take your site out of the load balancer.

## Testing the app

Your app's tests should not send email. The fake server on [Testing your integration](testing.md) patches the httpx2 functions the client uses, and with the [async addition](testing.md#faking-the-async-calls) the `AsyncClient` methods too, so it works for your views as well. One catch: building the app runs `mail.connect()`, which reads the environment and calls [login()](../reference/login.md#listmonk.login) against the fake. With no response registered for the health endpoint that login fails and switches the fixture's logged-in state back off. Skip `connect()` in tests, since the fixture has already put the client in its logged-in state:

``` python
def test_signup_sends_welcome(fake_listmonk, monkeypatch):
    monkeypatch.setattr(mail, 'connect', lambda: True)
    fake_listmonk.respond('POST', '/api/tx', json={'data': True})

    client = create_app().test_client()
    client.post('/signup', data={'email': 'jane@example.com', 'name': 'Jane'})

    sent = next(r for r in fake_listmonk.requests if r['path'] == '/api/tx')
    assert sent['json']['subscriber_email'] == 'jane@example.com'
```

The same applies to FastAPI: patch `mail.connect` before entering `with TestClient(app)`, which runs the lifespan handler. The async `connect()` is awaited there, so replace it with an async function:

``` python
async def connected() -> bool:
    return True


monkeypatch.setattr(mail, 'connect', connected)
```
