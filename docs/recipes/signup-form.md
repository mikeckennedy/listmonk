# Handle a signup form

Someone ticks "send me the newsletter" on your signup form. They might already be a subscriber (they bought something last year), might be blocklisted (they unsubscribed and came back), or might be new. One function covers all three.

``` python
import listmonk
from listmonk.models import SubscriberStatuses

NEWSLETTER = 7


def subscribe_to_newsletter(email: str, name: str, source: str) -> None:
    sub = listmonk.subscriber_by_email(email)

    if sub is None:
        listmonk.create_subscriber(email, name, list_ids={NEWSLETTER}, pre_confirm=True,
                                   attribs={'signup_source': source})
        return

    sub.attribs['signup_source'] = source
    # They asked again, so re-enable them even if they had unsubscribed before.
    listmonk.update_subscriber(sub, add_to_lists={NEWSLETTER}, status=SubscriberStatuses.enabled)
```

`pre_confirm=True` because your form collected consent; drop it to let Listmonk run double opt-in instead. The explicit `status=` matters: without it [update_subscriber()](../reference/update_subscriber.md#listmonk.update_subscriber) keeps whatever status the person has, which is the right default everywhere except here. See [Subscribers](../user-guide/subscribers.md) and [Lists and segmentation](../user-guide/lists.md#single-and-double-opt-in).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app).
