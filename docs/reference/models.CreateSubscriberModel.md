# models.CreateSubscriberModel

The payload used to create a new subscriber.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L155-L188)

``` python
models.CreateSubscriberModel()
```

This is the raw request body sent to Listmonk. The higher-level [create_subscriber](../reference/create_subscriber.md#listmonk.create_subscriber) helper populates it (always sending `status='enabled'`), and [update_subscriber](../reference/update_subscriber.md#listmonk.update_subscriber) reuses it as the full PUT body when updating an existing subscriber (with the caller-supplied status).

## Attributes

`email: str`  
The email address for the new subscriber (required).

`name: Optional[str]`  
The subscriber's display name, if any.

`status: str`  
The initial global status (required), e.g. `enabled`, `disabled`, or `blocklisted`.

`lists: list[int]`  
The IDs of the lists to subscribe this person to. Defaults to an empty list.

`preconfirm_subscriptions: bool`  
Required flag; when `True`, mark the new subscriptions as confirmed immediately (skipping double opt-in confirmation emails).

`attribs: dict[str, Any]`  
Arbitrary custom attributes to store against the subscriber. Defaults to an empty dict.

## Examples

``` python
>>> from listmonk.models import CreateSubscriberModel
>>> payload = CreateSubscriberModel(
...     email='some_user@talkpython.fm', status='enabled', preconfirm_subscriptions=True
... )
>>> payload.model_dump()['lists']
[]
```
