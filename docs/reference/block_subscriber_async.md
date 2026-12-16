# block_subscriber_async()

Add a subscriber to the blocklist, effectively unsubscribing them so they will not receive any mail.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1662-L1698)

``` python
block_subscriber_async(
    subscriber,
    timeout_config=None,
)
```

The async twin of block_subscriber(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a convenience wrapper around update_subscriber_async that sets the status to SubscriberStatuses.blocklisted. Listmonk also marks every one of the subscriber's list subscriptions `unsubscribed`, so reversing a block takes more than enable_subscriber_async(); use unblock_subscriber_async(). Use delete_subscriber_async instead if you want to remove the subscriber record entirely.

## Parameters

`subscriber: models.Subscriber`  
The subscriber to block/unsubscribe. Must have a valid id.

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
>>> (await listmonk.block_subscriber_async(sub)).status
'blocklisted'
```
