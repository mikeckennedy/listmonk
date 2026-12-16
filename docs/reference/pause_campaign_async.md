# pause_campaign_async()

Pause a campaign that is currently sending.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3374-L3405)

``` python
pause_campaign_async(
    campaign_id,
    timeout_config=None,
)
```

The async twin of pause_campaign(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a convenience wrapper around set_campaign_status_async that sets the status to CampaignStatuses.paused. A paused campaign can be resumed with start_campaign_async().

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to pause.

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
If the server rejects the transition (for example pausing a campaign that is not running).

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> await listmonk.pause_campaign_async(42)
```
