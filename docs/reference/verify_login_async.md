# verify_login_async()

Verify that the stored login credentials are still valid at the server.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2287-L2310)

``` python
verify_login_async(timeout_config=None)
```

The async twin of verify_login(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a thin alias for is_healthy_async(): it issues an authenticated request to the server's health endpoint using the cached credentials. Any error (not logged in, network failure, rejected credentials) is reported as False rather than raised.

## Parameters

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the stored credentials are still valid, False otherwise.

## Examples

``` python
>>> import listmonk
>>> await listmonk.verify_login_async()
True
```
