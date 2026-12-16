# confirm_optin_async()

Confirm a subscriber's opt-in to a list via the API.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1139-L1191)

``` python
confirm_optin_async(
    subscriber_uuid,
    list_uuid,
    timeout_config=None,
)
```

The async twin of confirm_optin(): await it. It takes the same arguments, returns the same result, and raises the same errors.

For opt-in lists, subscribers are added as unconfirmed first. Call this to opt them in, but only when they are genuinely opting in (for example, from your own opt-in form handled in your code). This submits the public opt-in form on the subscription endpoint rather than calling a JSON API, so HTTP errors are reported as a False return value rather than raised.

## Parameters

`subscriber_uuid: str`  
The Subscriber.uuid value for the subscriber. Must be non-empty.

`list_uuid: str`  
The MailingList.uuid value for the list. Must be non-empty.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the opt-in succeeded, False if the server responded with a non-success status.

## Raises

`ValueError`  
If subscriber_uuid or list_uuid is empty.

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

## Examples

``` python
>>> import listmonk
>>> sub = await listmonk.subscriber_by_email_async('some_user@talkpython.fm')
>>> lst = await listmonk.list_by_id_async(7)
>>> await listmonk.confirm_optin_async(sub.uuid, lst.uuid)
True
```
