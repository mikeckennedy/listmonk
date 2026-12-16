# set_campaign_status_async()

Move a campaign to a new lifecycle status.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3209-L3266)

``` python
set_campaign_status_async(
    campaign_id,
    status,
    timeout_config=None,
)
```

The async twin of set_campaign_status(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is how a campaign is actually sent: a draft only begins delivering once its status becomes `running`. Setting `paused` halts an in-flight send and `cancelled` stops it for good. Note that [update_campaign_async()](../reference/update_campaign_async.md#listmonk.update_campaign_async) cannot do this; the server exposes status changes on a separate endpoint.

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to transition.

`status: models.CampaignStatuses`  
The new status. Use the CampaignStatuses enum.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Campaign]`  
The updated Campaign as returned by the server, or None if no campaign with

the given ID exists.

## Raises

`ValueError`  
If `campaign_id` is falsy (e.g. 0), or `status` is a string that is not a CampaignStatuses value.

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server rejects the transition (for example starting a campaign that has already finished).

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> from listmonk.models import CampaignStatuses
>>> await listmonk.set_campaign_status_async(42, CampaignStatuses.running)
```
