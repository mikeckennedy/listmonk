# cancel_campaign_async()

Stop a campaign for good.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3443-L3477)

``` python
cancel_campaign_async(
    campaign_id,
    timeout_config=None,
)
```

The async twin of cancel_campaign(): await it. It takes the same arguments, returns the same result, and raises the same errors.

This is a convenience wrapper around set_campaign_status_async that sets the status to CampaignStatuses.cancelled. Unlike pause_campaign_async(), a cancelled campaign cannot be resumed.

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to cancel.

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
If the server rejects the transition (for example cancelling a campaign that has already finished).

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> await listmonk.cancel_campaign_async(42)
```
