# subscriber_by_email_async()

Retrieve a single subscriber by their email address (e.g. "some_user@talkpython.fm").

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L588-L630)

``` python
subscriber_by_email_async(
    email,
    timeout_config=None,
)
```

The async twin of subscriber_by_email(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The email is matched case-insensitively and without surrounding whitespace, the same way Listmonk enforces email uniqueness, and the first matching subscriber is returned. The address is sent as a quoted SQL literal (embedded quotes escaped, the whole filter URL-encoded), so untrusted input cannot widen the match.

## Parameters

`email: str`  
Email address of the subscriber to look up (e.g. "some_user@talkpython.fm").

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Subscriber]`  
The matching models.Subscriber, or None if no subscriber has that email.

## Raises

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`ValidationError`  
If the server returns an empty body or invalid JSON.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

## Examples

``` python
>>> import listmonk
>>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
>>> sub.id if sub else None
201
```
