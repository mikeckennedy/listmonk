# campaign_preview_by_id_async()

Get the rendered preview of a campaign with the given ID.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2657-L2687)

``` python
campaign_preview_by_id_async(
    campaign_id,
    timeout_config=None,
)
```

The async twin of campaign_preview_by_id(): await it. It takes the same arguments, returns the same result, and raises the same errors.

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to preview, e.g. 7.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`models.CampaignPreview`  
A CampaignPreview object whose `preview` attribute holds the rendered

HTML body returned by the server.

## Raises

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

## Examples

``` python
>>> import listmonk
>>> (await listmonk.campaign_preview_by_id_async(7)).preview[:15]
'<!doctype html>'
```
