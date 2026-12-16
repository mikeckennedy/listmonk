# Add a health check to your app

Your load balancer or orchestrator asks your app whether it is healthy. If the answer should include "can we send email?", this is the check, and it is built to answer fast even when the mail server is down.

``` python
import httpx2
import listmonk


def listmonk_ok() -> bool:
    return listmonk.is_healthy(timeout_config=httpx2.Timeout(timeout=3))
```

[is_healthy()](../reference/is_healthy.md#listmonk.is_healthy) never raises; it returns `False` for an unreachable server, a rejected credential, or a client that was never configured, so it is safe to call from a readiness probe. The short timeout keeps the probe fast when the mail server is down. See [Errors and troubleshooting](../user-guide/error-handling.md#timeouts).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). In async code, await the `_async` twin of each call; see [Async](../user-guide/async.md).
