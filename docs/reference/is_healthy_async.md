# is_healthy_async()

Check whether the server is reachable and the stored credentials are valid.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2224-L2256)

``` python
is_healthy_async(timeout_config=None)
```

The async twin of is_healthy(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Issues an authenticated GET to the Listmonk health endpoint using the cached username and password. This call is defensive: any failure--the URL base not being set, not being logged in, a network error, a non-2xx response, or an unparseable body--is caught and reported as False, so it never raises.

## Parameters

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the server responded healthy with valid credentials, False

otherwise.

## Examples

``` python
>>> import listmonk
>>> await listmonk.is_healthy_async()
True
```
