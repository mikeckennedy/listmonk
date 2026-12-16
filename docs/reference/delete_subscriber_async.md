# delete_subscriber_async()

Completely delete a subscriber from your system (as if they were never there).

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1033-L1083)

``` python
delete_subscriber_async(
    email=None,
    overriding_subscriber_id=None,
    timeout_config=None,
)
```

The async twin of delete_subscriber(): await it. It takes the same arguments, returns the same result, and raises the same errors.

If your goal is to unsubscribe them rather than erase them, use block_subscriber_async instead. The email is normalized (lowercased and stripped) before lookup. When both arguments are given, overriding_subscriber_id takes precedence.

## Parameters

`email: Optional[str] = None`  
Email of the subscriber to delete. Required unless overriding_subscriber_id is provided.

`overriding_subscriber_id: Optional[int] = None`  
Optional ID of the subscriber to delete; takes precedence over email.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the subscriber was successfully deleted. False if no subscriber matched the given email

(when no overriding id was provided) or if the server reported the delete as unsuccessful.

## Raises

`ValueError`  
If neither email nor overriding_subscriber_id is provided.

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the server returns an empty or invalid JSON response.

## Examples

``` python
>>> import listmonk
>>> await listmonk.delete_subscriber_async('some_user@talkpython.fm')
True
>>> await listmonk.delete_subscriber_async(overriding_subscriber_id=201)
True
```
