# disable_subscriber_async()

Set a subscriber's status to disabled, pausing their subscription so they will not receive campaigns.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1517-L1547)

``` python
disable_subscriber_async(
    subscriber,
    timeout_config=None,
)
```

The async twin of disable_subscriber(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a convenience wrapper around update_subscriber_async that changes only the status.

## Parameters

`subscriber: models.Subscriber`  
The subscriber to disable. Must have a valid id.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Subscriber]`  
The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

## Raises

`ValueError`  
If subscriber is None or has no id.

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the follow-up fetch returns an empty or invalid JSON response.

## Examples

``` python
>>> import listmonk
>>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
>>> (await listmonk.disable_subscriber_async(sub)).status
'disabled'
```
