# models.SubscriberStatuses

The global status of a subscriber on the Listmonk instance.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L9-L27)

``` python
models.SubscriberStatuses()
```

## Attributes

`enabled`  
The subscriber is active and will receive campaigns.

`disabled`  
The subscriber is paused and will not receive campaigns.

`blocklisted`  
The subscriber has been blocked and will not receive any mail.

## Examples

``` python
>>> import listmonk
>>> from listmonk.models import SubscriberStatuses
>>> sub = listmonk.subscriber_by_email('some_user@talkpython.fm')
>>> listmonk.update_subscriber(sub, status=SubscriberStatuses.disabled).status
'disabled'
```
