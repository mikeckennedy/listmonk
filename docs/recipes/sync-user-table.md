# Sync your user table into a list

A nightly job that makes sure every active customer is on the "customers" list, creating anyone Listmonk has not seen yet.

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
        ids.append(sub.id)

    for start in range(0, len(ids), 500):
        listmonk.add_subscribers_to_lists(ids[start : start + 500], [CUSTOMERS])
```

[add_subscribers_to_lists()](../reference/add_subscribers_to_lists.md#listmonk.add_subscribers_to_lists) takes IDs, de-duplicates them, and returns `False` rather than raising on an error, so check it if you need to. People already on the list are simply left there. This loop makes one lookup per user; for a very large table, pull everyone with [subscribers()](../reference/subscribers.md#listmonk.subscribers) once and build a dict by email instead. See [Lists and segmentation](../user-guide/lists.md#membership).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app).
