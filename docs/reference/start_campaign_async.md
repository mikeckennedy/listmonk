# start_campaign_async()

Start sending a campaign.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3303-L3334)

``` python
start_campaign_async(
    campaign_id,
    timeout_config=None,
)
```

The async twin of start_campaign(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a convenience wrapper around set_campaign_status_async that sets the status to CampaignStatuses.running.

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to start.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Campaign]`  
The updated Campaign as returned by the server, or None if no campaign with

the given ID exists.

## Raises

`ValueError`  
If `campaign_id` is falsy (e.g. 0).

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server rejects the transition (for example starting a campaign that has already finished).

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> await listmonk.start_campaign_async(42)
```
