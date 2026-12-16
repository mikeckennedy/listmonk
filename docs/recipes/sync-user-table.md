# Sync your user table into a list

A nightly job that puts every customer not already on the "customers" list onto it, creating anyone Listmonk has not seen yet, without signing anyone back up who left.

``` python
import listmonk

CUSTOMERS = 9


def sync_customers(users: list[tuple[str, str]]) -> None:
    """users is a list of (email, name) pairs from your own database."""
    ids: list[int] = []
    for email, name in users:
        sub = listmonk.subscriber_by_email(email)
        if sub is None:
            sub = listmonk.create_subscriber(email, name, pre_confirm=True)
        elif sub.status == 'blocklisted' or any(lst['id'] == CUSTOMERS for lst in sub.lists):
            continue  # already on the list, unsubscribed from it, or never to be emailed
        ids.append(sub.id)

    for start in range(0, len(ids), 500):
        listmonk.add_subscribers_to_lists(ids[start : start + 500], [CUSTOMERS])
```

[add_subscribers_to_lists()](../reference/add_subscribers_to_lists.md#listmonk.add_subscribers_to_lists) takes IDs, de-duplicates them, and returns `False` rather than raising on an error, so check it if you need to. It also sets every subscription it touches to `confirmed`, including one the person had unsubscribed from, so the loop skips anyone who already has a membership on the list (confirmed, unconfirmed, or unsubscribed) and anyone blocklisted. Passing them would quietly sign people back up who asked to leave. This loop makes one lookup per user; for a very large table, pull everyone with [subscribers()](../reference/subscribers.md#listmonk.subscribers) once and build a dict by email instead. See [Lists and segmentation](../user-guide/lists.md#membership).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). In async code, await the `_async` twin of each call; see [Async](../user-guide/async.md).
