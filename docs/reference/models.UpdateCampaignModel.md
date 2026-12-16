# models.UpdateCampaignModel

The payload used to update an existing campaign.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L310-L333)

``` python
models.UpdateCampaignModel()
```

Shares all fields with [CreateCampaignModel](../reference/models.CreateCampaignModel.md#listmonk.models.CreateCampaignModel). As a safeguard, a `send_at` value that is already in the past is dropped (set to `None`) before sending, so that updating a campaign does not fail on a stale scheduled time.

## Examples

``` python
>>> import datetime
>>> from listmonk.models import UpdateCampaignModel
>>> stale = datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)
>>> UpdateCampaignModel(template_id=1, send_at=stale).send_at is None
True
```

## Methods

| Name | Description |
|----|----|
| [validate_send_at()](#listmonk.models.UpdateCampaignModel.validate_send_at) | Listmonk rejects an update whose scheduled send time has passed, so a past send_at becomes None. |

### validate_send_at()

Listmonk rejects an update whose scheduled send time has passed, so a past send_at becomes None.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L326-L333)

``` python
validate_send_at(fld)
```
