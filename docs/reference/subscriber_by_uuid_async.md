# subscriber_by_uuid_async()

Retrieve a single subscriber by their UUID (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L780-L821)

``` python
subscriber_by_uuid_async(
    subscriber_uuid,
    timeout_config=None,
)
```

The async twin of subscriber_by_uuid(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The UUID is matched against `subscribers.uuid` on the server and the first matching subscriber is returned. The value is sent as a quoted SQL literal, so a malformed UUID matches nothing rather than widening the filter.

## Parameters

`subscriber_uuid: str`  
UUID of the subscriber to look up (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Subscriber]`  
The matching models.Subscriber, or None if no subscriber has that UUID.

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
>>> sub = await listmonk.subscriber_by_uuid_async('c37786af-e6ab-4260-9b49-740a8cd6a7ed')
>>> sub.email if sub else None
'some_user@talkpython.fm'
```
