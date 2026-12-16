# unblock_subscriber()

Reverse block_subscriber(): enable the subscriber and confirm their list subscriptions.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1706-L1755)

``` python
unblock_subscriber(
    subscriber,
    list_ids=None,
    timeout_config=None,
)
```

Blocking a subscriber marks every one of their subscriptions `unsubscribed`, and enable_subscriber() alone leaves them that way, so the subscriber would be enabled but receive nothing. This sets the status to enabled and then confirms the subscriber on `list_ids` with add_subscribers_to_lists(), which resubscribes them on lists they had left and subscribes them to any they were not on.

## Parameters

`subscriber: models.Subscriber`  
The subscriber to unblock. Must have a valid id.

`list_ids: Optional[typing.Iterable[int]] = None`  
The list IDs to confirm the subscriber on. Defaults to None, which means every list on `subscriber.lists`; pass an empty iterable to only change the status.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Subscriber]`  
The refreshed subscriber object from the server, or None if the subscriber can no longer be found.

Check each entry's `subscription_status` in [lists](../reference/lists.md#listmonk.lists) to confirm the result: if the list update is

refused, the subscriber is still enabled but those subscriptions are unchanged.

## Raises

`ValueError`  
If subscriber is None or has no id.

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

`httpx2.HTTPStatusError`  
If the status update is refused with a 4xx or 5xx status.

`ValidationError`  
If the follow-up fetch returns an empty or invalid JSON response.

## Examples

``` python
>>> import listmonk
>>> sub = listmonk.subscriber_by_id(201)
>>> sub = listmonk.unblock_subscriber(sub)
>>> sub.status, {lst['subscription_status'] for lst in sub.lists}
('enabled', {'confirmed'})
```
