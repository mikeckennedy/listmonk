# Lists and segmentation

Lists are how Listmonk decides who gets what. A campaign targets one or more lists; a subscriber belongs to any number of them. Most apps have a handful (the newsletter, the product announcements, the beta testers) and manage membership from code as people sign up, upgrade, and leave.

Every call on this page has an awaitable `_async` twin, such as `await listmonk.lists_async()`, for async code. See [Async](async.md).

## Reading lists

``` python
for lst in listmonk.lists():
    print(lst.id, lst.name, lst.type, lst.optin, lst.subscriber_count)

newsletter = listmonk.list_by_id(7)
```

[`lists()`](../reference/lists.md) returns every list on the instance in one request. [`list_by_id()`](../reference/list_by_id.md) returns a [`MailingList`](../reference/models.MailingList.md) and, unlike the subscriber lookups, raises rather than returning `None` when the ID is unknown: [listmonk.errors.ValidationError](../reference/errors.ValidationError.md#listmonk.errors.ValidationError), or `httpx2.HTTPStatusError` if the server answers with an error status. Each model carries the list's `uuid`, which you will need for opt-in confirmation below, and a `subscriber_statuses` breakdown with the count still awaiting confirmation.

## Creating and changing lists

``` python
beta = listmonk.create_list('Beta testers', list_type='private', optin='single', tags=['product'])

listmonk.update_list(beta.id, description='People trying the new editor')
listmonk.update_list(beta.id, status='archived')

listmonk.delete_list(beta.id)
```

[`create_list()`](../reference/create_list.md) needs a name; `list_type` is `public` or `private` (public lists appear on Listmonk's public subscription form) and `optin` is `single` or `double`. Both are validated before the request goes out. [`update_list()`](../reference/update_list.md) sends only the fields you pass, so an update that mentions just `description` leaves everything else alone; `status` can move a list between `active` and `archived`. [`delete_list()`](../reference/delete_list.md) checks that the list exists first, with [list_by_id()](../reference/list_by_id.md#listmonk.list_by_id), and raises the same way if it does not.

## Membership

There are three ways to put people on lists, suited to three different moments.

At signup, pass `list_ids` to [`create_subscriber()`](../reference/create_subscriber.md).

For one person later on, use [`update_subscriber()`](../reference/update_subscriber.md) with `add_to_lists` and `remove_from_lists`. The result is the person's current lists, minus the removals, plus the additions, though a list they had unsubscribed from stays unsubscribed (see below).

For many people at once, use [`add_subscribers_to_lists()`](../reference/add_subscribers_to_lists.md):

``` python
ok = listmonk.add_subscribers_to_lists([201, 202, 203], [7, 9])
ok = listmonk.add_subscribers_to_lists([201], [7], status='unconfirmed')
```

It de-duplicates both ID sets, sets every subscription it touches to `confirmed` unless you say `unconfirmed`, and returns `False` rather than raising when either set is empty or the server answers with an error. It takes subscriber IDs, not emails, so look people up first; the [sync recipe](../recipes/sync-user-table.md) does that in bulk. "Every subscription it touches" includes people already on the list, and people who unsubscribed from it: they come back `confirmed`. That makes it the way to put someone back on a list they left, and a mistake in any bulk job that might include people who chose to leave, so filter those out first, as the sync recipe does.

## Single and double opt-in

Every list is one or the other, set with `optin='single'` or `'double'` on [`create_list()`](../reference/create_list.md). Either way, a new subscription starts as `unconfirmed` unless you pre-confirm it. What that means depends on the list.

On a single opt-in list, `unconfirmed` is enough: the person receives campaigns sent to the list straight away.

On a double opt-in list, campaigns go only to `confirmed` subscribers, so here is what the person sees. When a subscriber is created on such a list, by [create_subscriber()](../reference/create_subscriber.md#listmonk.create_subscriber) without `pre_confirm` or through Listmonk's own signup form or admin, Listmonk emails them a confirmation message (its "opt-in" system template, as long as "Send opt-in confirmation" is on in Listmonk's settings). The message has a link to Listmonk's opt-in page, which confirms the subscription, after a "Confirm subscription" button if Listmonk is set to ask. Their subscription to the list becomes `confirmed`, and the next campaign reaches them. Until they click, it stays `unconfirmed` and they get nothing from that list.

When your own app has already collected consent (a checkbox on your signup form, say) you can skip the email by passing `pre_confirm=True` to [create_subscriber()](../reference/create_subscriber.md#listmonk.create_subscriber), and [update_subscriber()](../reference/update_subscriber.md#listmonk.update_subscriber) confirms the subscriber's `unconfirmed` memberships (but never brings back an `unsubscribed` one). When you want Listmonk to run the confirmation flow, leave `pre_confirm` off.

If you run your own confirmation page and want to confirm a double opt-in from code, use [`confirm_optin()`](../reference/confirm_optin.md) with the subscriber's and the list's UUIDs:

``` python
sub = listmonk.subscriber_by_email('jane@example.com')
newsletter = listmonk.list_by_id(7)
confirmed = listmonk.confirm_optin(sub.uuid, newsletter.uuid)  # True or False
```

This submits Listmonk's public opt-in form rather than calling a JSON endpoint, so it reports failure as `False` instead of raising. Only call it when the person has genuinely opted in.

## Choosing a list to segment on

Lists are the right tool when membership is a decision someone made or a stage they are in: subscribed to the newsletter, enrolled in a course, invited to the beta. For slicing by a property of the person (city, plan, signup date) you do not need a list at all; store the property in `attribs` and filter with `subscribers(query_text=...)`, as shown in [Subscribers](subscribers.md#finding-many). Campaigns can target a list, and Listmonk's own UI can save a query as a segment, so both approaches end up usable from the campaign side.
