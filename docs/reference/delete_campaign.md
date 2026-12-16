# delete_campaign()

Completely delete a campaign from your system.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1600-L1636)

``` python
delete_campaign(
    campaign_id,
    timeout_config=None,
)
```

The campaign is first looked up by ID; if no such campaign exists the function returns False without issuing a delete request.

## Parameters

`campaign_id: int`  
The numeric ID of the campaign to delete.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the campaign was successfully deleted; False if no campaign with

the given ID was found or the server reported it was not deleted.

## Raises

`ValueError`  
If `campaign_id` is falsy (e.g. 0).

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> listmonk.delete_campaign(7)
True
```
