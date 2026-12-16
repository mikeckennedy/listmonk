# lists_async()

Get all mailing lists on the server.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L283-L315)

``` python
lists_async(timeout_config=None)
```

The async twin of lists(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Retrieves every mailing list in a single request (paged at one large page), so no manual pagination is required.

## Parameters

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`list[models.MailingList]`  
A list of MailingList objects with the full details of each list. Returns

an empty list if the server has no mailing lists.

## Raises

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

`ValidationError`  
If the server returns an empty or invalid JSON response.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

## Examples

``` python
>>> import listmonk
>>> for lst in await listmonk.lists_async():
...     print(lst.id, lst.name, lst.subscriber_count)
1 Main Newsletter 1250
```
