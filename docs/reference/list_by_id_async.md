# list_by_id_async()

Get the full details of a single mailing list by its ID.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L355-L385)

``` python
list_by_id_async(
    list_id,
    timeout_config=None,
)
```

The async twin of list_by_id(): await it. It takes the same arguments, returns the same result, and raises the same errors.

## Parameters

`list_id: int`  
The numeric ID of the list to retrieve, e.g. 7.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`models.MailingList`  
A MailingList object with the full details of the requested list.

## Raises

`OperationNotAllowedError`  
If the base URL is not set or you are not logged in.

`ValidationError`  
If the server returns an empty or invalid JSON response, no list, a different list, a list it cannot parse, or a result set that does not contain the requested list_id (a workaround for a known Listmonk server quirk).

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

## Examples

``` python
>>> import listmonk
>>> lst = await listmonk.list_by_id_async(7)
>>> lst.name, lst.optin
('Course Announcements', 'double')
```
