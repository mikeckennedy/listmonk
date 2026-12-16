# Handle an unsubscribe link

Your app has its own unsubscribe page. Decide whether the click means "take me off this one list" or "never email me again"; they are different calls.

``` python
import listmonk


def unsubscribe(email: str, list_id: int | None = None) -> bool:
    sub = listmonk.subscriber_by_email(email)
    if sub is None:
        return False

    if list_id is not None:
        listmonk.update_subscriber(sub, remove_from_lists={list_id})   # just this list
    else:
        listmonk.block_subscriber(sub)                                  # everything, for good
    return True
```

[block_subscriber()](../reference/block_subscriber.md#listmonk.block_subscriber) keeps the record with a `blocklisted` status, so a later import or sync cannot accidentally resurrect them. Use [delete_subscriber()](../reference/delete_subscriber.md#listmonk.delete_subscriber) only for a genuine "forget me" request. See [Pausing, unsubscribing, and deleting](../user-guide/subscribers.md#pausing-unsubscribing-and-deleting).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app).
