# Handle a signup form

Someone ticks "send me the newsletter" on your signup form. They might already be a subscriber (they bought something last year), might be blocklisted (they unsubscribed and came back), or might be new. One function covers all three.

``` python
import listmonk

NEWSLETTER = 7


def subscribe_to_newsletter(email: str, name: str, source: str) -> None:
    sub = listmonk.subscriber_by_email(email)

    if sub is None:
        listmonk.create_subscriber(
            email, name, list_ids={NEWSLETTER}, pre_confirm=True, attribs={'signup_source': source}
        )
        return

    sub.attribs['signup_source'] = source
    # They asked again, so enable them and confirm the newsletter even if they had unsubscribed before.
    listmonk.unblock_subscriber(sub, list_ids={NEWSLETTER})
```

`pre_confirm=True` because your form collected consent; drop it to let Listmonk run double opt-in instead. For someone Listmonk already knows, [unblock_subscriber()](../reference/unblock_subscriber.md#listmonk.unblock_subscriber) sets them `enabled`, saves the changed attributes, and confirms the newsletter subscription, including one they had unsubscribed from. `update_subscriber(sub, add_to_lists={NEWSLETTER})` would not do that last part: it leaves an `unsubscribed` subscription unsubscribed, which is the right default everywhere except a fresh signup. Two side effects come with it. It re-enables anyone `disabled` or `blocklisted`, including someone an admin blocked or Listmonk blocklisted after bounces, so check `sub.status` first if your app should refuse those. And a returning person is confirmed directly, along with any other pending double opt-ins they have, because the update is sent with Listmonk's `preconfirm_subscriptions` flag; `pre_confirm` only decides the opt-in flow for new people. See [Subscribers](../user-guide/subscribers.md) and [Lists and segmentation](../user-guide/lists.md#single-and-double-opt-in).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). For an async app, [Handle a signup form in an async app](signup-form-async.md) is this recipe written with the `_async` calls.
