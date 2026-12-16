# update_subscriber_async()

Update many aspects of a subscriber: email and name, custom attribute data, list membership, and status.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1389-L1453)

``` python
update_subscriber_async(
    subscriber,
    add_to_lists=None,
    remove_from_lists=None,
    status=None,
    timeout_config=None,
)
```

The async twin of update_subscriber(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Final list membership is computed from the subscriber's existing lists minus `remove_from_lists` plus `add_to_lists`. The subscriber keeps whatever global status they already have unless you pass `status`; a disabled or blocklisted subscriber stays that way after a name or attribute change. You can enable, disable, or block a subscriber here, but if that is all you want to do there are dedicated, simpler functions (enable_subscriber_async, disable_subscriber_async, block_subscriber_async, unblock_subscriber_async).

The update is sent with Listmonk's `preconfirm_subscriptions` set, which has two effects worth knowing:

- Every `unconfirmed` subscription the subscriber has becomes `confirmed`, even on an update that only changes a name or an attribute. A pending double opt-in is confirmed without the subscriber clicking the link.
- `unsubscribed` subscriptions stay unsubscribed, including on lists passed in `add_to_lists` that the subscriber had left. To resubscribe someone, use add_subscribers_to_lists_async() with `status='confirmed'`, or unblock_subscriber_async() after a block.

## Parameters

`subscriber: models.Subscriber`  
The full subscriber object to update, with the changed fields already set. Must have a valid id.

`add_to_lists: Optional[set[int]] = None`  
List IDs to add this subscriber to. Defaults to None (treated as an empty set).

`remove_from_lists: Optional[set[int]] = None`  
List IDs to remove this subscriber from. Defaults to None (treated as an empty set).

`status: Optional[SubscriberStatuses] = None`  
The subscriber's new status, one of SubscriberStatuses.enabled, .disabled, or .blocklisted. Defaults to None, which keeps the status already on `subscriber` (or `enabled` if the object carries no status at all).

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Subscriber]`  
The refreshed subscriber object fetched from the server after the update, or None if the subscriber

can no longer be found.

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
>>> sub.name = 'Some User'
>>> sub.attribs['rating'] = 7
>>> sub = await listmonk.update_subscriber_async(sub, add_to_lists={4}, remove_from_lists={5})
>>> sub.attribs['rating']
7
```
