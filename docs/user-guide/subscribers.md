# Subscribers

A subscriber is a person: an email address, an optional name, a global status, a bag of custom attributes, and the lists they are on. Almost everything your app does with Listmonk starts here.

Every call on this page has an awaitable `_async` twin, such as `await listmonk.create_subscriber_async(...)`, for async code. See [Async](async.md).

## Creating one

``` python
sub = listmonk.create_subscriber(
    'jane@example.com',
    'Jane Doe',
    list_ids={1, 7},
    pre_confirm=True,
    attribs={'plan': 'pro', 'signup_source': 'webinar'},
)
print(sub.id, sub.uuid)
```

[`create_subscriber()`](../reference/create_subscriber.md) lowercases and strips the email, strips the name, and always creates the person with a global status of `enabled`. The `list_ids` set is optional. `pre_confirm=True` tells Listmonk that your app already obtained consent, so it marks the subscriptions confirmed and sends no double opt-in email; leave it off for a double opt-in list and Listmonk will ask the person to confirm. `attribs` is any JSON-serialisable dict and is stored as-is.

If the email already exists, Listmonk answers 409 and the client raises `httpx2.HTTPStatusError`. Look the person up first when that is a possibility; the [signup recipe](../recipes/signup-form.md) does exactly that.

## Finding one

``` python
by_email = listmonk.subscriber_by_email('jane@example.com')
by_id = listmonk.subscriber_by_id(201)
by_uuid = listmonk.subscriber_by_uuid('c37786af-e6ab-4260-9b49-740a8cd6a7ed')
```

All three return a [`Subscriber`](../reference/models.Subscriber.md) or `None`. They never raise just because nobody matched.

Two of them have a permission requirement worth knowing about. [`subscriber_by_email()`](../reference/subscriber_by_email.md) and [`subscriber_by_uuid()`](../reference/subscriber_by_uuid.md) send a server-side SQL filter, so the API user's role needs `subscribers:sql_query` or the server answers 403. So does [`delete_subscriber()`](../reference/delete_subscriber.md) when given an email, since it looks the subscriber up first; `overriding_subscriber_id=` skips the lookup. [`subscriber_by_id()`](../reference/subscriber_by_id.md) uses Listmonk's direct per-subscriber endpoint and needs only ordinary read permission. The value you pass to the email and UUID lookups is sent as a quoted SQL literal with embedded quotes escaped, so user-supplied input cannot widen the match.

## Finding many

``` python
on_the_list = listmonk.subscribers(list_id=7)
in_portland = listmonk.subscribers(query_text="subscribers.attribs->>'city' = 'Portland'")
both = listmonk.subscribers(query_text="subscribers.status = 'enabled'", list_id=7)
```

[`subscribers()`](../reference/subscribers.md) fetches every match, 500 per page, and joins the pages, ordered by `updated_at` descending. With no arguments it returns the whole instance, so give it a long `timeout_config` on a big one. The `query_text` is Listmonk's SQL-like filter over the [subscribers](../reference/subscribers.md#listmonk.subscribers) table; custom attributes live in a JSONB column and are reached with `->>`. The [Listmonk querying docs](https://listmonk.app/docs/querying-and-segmentation/) cover the syntax. Filtering by `list_id` alone needs no special permission; passing `query_text` needs `subscribers:sql_query`.

Values you interpolate into `query_text` yourself are your responsibility. Quote them as SQL literals and never splice raw user input into the filter.

## Changing one

Updates follow one pattern across the whole library: fetch the model, change what you like, pass it back. The client sends the whole record to the server and returns the server's fresh copy.

``` python
sub = listmonk.subscriber_by_email('jane@example.com')
sub.name = 'Jane A. Doe'
sub.attribs['plan'] = 'enterprise'
sub = listmonk.update_subscriber(sub, add_to_lists={4}, remove_from_lists={7})
```

[`update_subscriber()`](../reference/update_subscriber.md) works out list membership as "the lists she is on now, minus `remove_from_lists`, plus `add_to_lists`", and confirms any of those subscriptions that are `unconfirmed`. A list she had unsubscribed from stays unsubscribed, even if you pass it in `add_to_lists`. Her global status is kept as it is unless you pass `status=`, so changing a blocklisted person's name does not put them back on your lists. The return value is the subscriber re-fetched from the server, or `None` in the unlikely case that the re-fetch finds nothing.

Because the whole record is sent, two callers updating the same subscriber at the same time will overwrite each other. Fetch, change, and update in one short sequence.

Email addresses are unique in Listmonk, which matters when a user changes theirs in your app. If the new address already belongs to another subscriber (they signed up for the newsletter separately, say), Listmonk refuses the update and [update_subscriber()](../reference/update_subscriber.md#listmonk.update_subscriber) raises `httpx2.HTTPStatusError`. Current Listmonk versions answer that with a 500 carrying the database's duplicate-key message rather than a tidy 409, so check before you change:

``` python
existing = listmonk.subscriber_by_email(new_email)
if existing is None or existing.id == sub.id:
    sub.email = new_email
    sub = listmonk.update_subscriber(sub)
else:
    ...  # two records for one person: decide which to keep, then delete_subscriber() the other
```

The same goes for [`create_subscriber()`](../reference/create_subscriber.md) with an address Listmonk already has: it raises `httpx2.HTTPStatusError` (a 409, "E-mail already exists."), which is why the [signup recipe](../recipes/signup-form.md) looks the person up first.

## Pausing, unsubscribing, and deleting

People pause, people leave, and sometimes people ask to be forgotten. Those are three different operations.

``` python
sub = listmonk.disable_subscriber(sub)  # status 'disabled': delivery paused, reversible
sub = listmonk.enable_subscriber(sub)  # status 'enabled': back on

sub = listmonk.block_subscriber(sub)  # status 'blocklisted': the real unsubscribe
sub = listmonk.unblock_subscriber(sub)  # status 'enabled', lists confirmed again

listmonk.delete_subscriber('jane@example.com')  # gone, by email
listmonk.delete_subscriber(overriding_subscriber_id=201)  # gone, by ID, no lookup first
```

[`disable_subscriber()`](../reference/disable_subscriber.md) and [`enable_subscriber()`](../reference/enable_subscriber.md) toggle delivery without touching anything else. [`block_subscriber()`](../reference/block_subscriber.md) is the proper unsubscribe: the record stays, so a later import cannot accidentally resurrect the person, but nothing is sent to them again. Listmonk also marks every one of their list subscriptions `unsubscribed`, so [enable_subscriber()](../reference/enable_subscriber.md#listmonk.enable_subscriber) alone does not undo a block: the subscriber comes back enabled but on no list that sends to them. [`unblock_subscriber()`](../reference/unblock_subscriber.md) enables them and confirms their lists again (their current lists by default, or the `list_ids` you pass). [`delete_subscriber()`](../reference/delete_subscriber.md) removes the record entirely and returns `False` if the email matched nobody.

If someone wants off one list but not the others, that is not a change to their global status at all. Mark that one subscription unsubscribed with `add_subscribers_to_lists([sub.id], [list_id], status='unsubscribed')`, as Listmonk's own unsubscribe link does. `update_subscriber(sub, remove_from_lists={list_id})` deletes the membership instead, which also deletes the record that they chose to leave, so a later bulk add or sync can sign them back up.

Every [update_subscriber()](../reference/update_subscriber.md#listmonk.update_subscriber) call, and so every wrapper above, confirms the subscriber's `unconfirmed` subscriptions, because it is sent with Listmonk's `preconfirm_subscriptions` flag. An update that only changes a name or an attribute will therefore confirm a pending double opt-in. It does not touch `unsubscribed` subscriptions; to put someone back on a list they left, use `add_subscribers_to_lists([sub.id], {list_id}, status='confirmed')`. For someone who blocked everything or is coming back through a signup form, [`unblock_subscriber(sub, list_ids=...)`](../reference/unblock_subscriber.md) enables them and confirms those lists in one call, as the [signup recipe](../recipes/signup-form.md) shows.

## Reading the model

A [`Subscriber`](../reference/models.Subscriber.md) carries `id`, `uuid`, `email`, `name`, `status`, `attribs`, `created_at`, `updated_at`, and [lists](../reference/lists.md#listmonk.lists). The [lists](../reference/lists.md#listmonk.lists) field is a list of dicts straight from the server, each with the list `id`, `name`, and the `subscription_status` (`confirmed`, `unconfirmed`, or `unsubscribed`) for that membership. Calling `model_dump()` on a subscriber reduces [lists](../reference/lists.md#listmonk.lists) to plain IDs and formats the timestamps the way the API expects.
