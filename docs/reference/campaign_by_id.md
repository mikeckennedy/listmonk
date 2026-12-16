# campaign_by_id()

Get the full details of a campaign with the given ID.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1408-L1443)

``` python
campaign_by_id(
    campaign_id,
    timeout_config=None,
)
```

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to fetch, e.g. 7.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Campaign]`  
A Campaign object with the full details of the campaign, or None if no

campaign has that ID (Listmonk answers an unknown ID with HTTP 400).

## Raises

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status other than the 400 it uses for an unknown ID.

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> campaign = listmonk.campaign_by_id(7)
>>> campaign.status if campaign else None
'draft'
```
