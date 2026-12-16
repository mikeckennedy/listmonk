# Handle a signup form in an async app

The same job as [Handle a signup form](signup-form.md), for an app built on FastAPI, Starlette, Quart, Litestar, or async Django views. The logic is identical. Each call is the `_async` twin, awaited, so the event loop keeps serving other visitors while Listmonk answers.

``` python
import os
from contextlib import asynccontextmanager

import listmonk
from fastapi import FastAPI
from pydantic import BaseModel

NEWSLETTER = 7


async def subscribe_to_newsletter(email: str, name: str, source: str) -> None:
    sub = await listmonk.subscriber_by_email_async(email)

    if sub is None:
        await listmonk.create_subscriber_async(
            email, name, list_ids={NEWSLETTER}, pre_confirm=True, attribs={'signup_source': source}
        )
        return

    sub.attribs['signup_source'] = source
    # They asked again, so enable them and confirm the newsletter even if they had unsubscribed before.
    await listmonk.unblock_subscriber_async(sub, list_ids={NEWSLETTER})


@asynccontextmanager
async def lifespan(app: FastAPI):
    listmonk.set_url_base(os.environ['LISTMONK_URL'])
    if not await listmonk.login_async(os.environ['LISTMONK_USER'], os.environ['LISTMONK_TOKEN']):
        print('Listmonk rejected the credentials or is unreachable; signups will fail until it is back.')
    yield


app = FastAPI(lifespan=lifespan)


class Signup(BaseModel):
    email: str
    name: str


@app.post('/newsletter')
async def newsletter_signup(form: Signup):
    await subscribe_to_newsletter(form.email, form.name, source='footer-form')
    return {'ok': True}
```

Everything the [sync recipe](signup-form.md) says about `pre_confirm=True` and [unblock_subscriber()](../reference/unblock_subscriber.md#listmonk.unblock_subscriber) holds here too: a new person is created already confirmed, and a returning one is enabled and confirmed on the newsletter even if they had unsubscribed. The login happens once per worker, in the lifespan handler; [set_url_base()](../reference/set_url_base.md#listmonk.set_url_base) makes no request, so it has no twin and is called directly.

If Listmonk is unreachable or answers with an error status, the lookup or the create raises an `httpx2.HTTPError` out of the view, and the visitor gets a 500. To accept the signup anyway and add them later, catch it around `subscribe_to_newsletter()` and queue a retry. [In your web app](../user-guide/web-apps.md#fastapi) shows the pattern, and [Async](../user-guide/async.md) covers the twins in full.
