# template_by_id_async()

Retrieve a single template by its numeric ID.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3860-L3900)

``` python
template_by_id_async(
    template_id,
    timeout_config=None,
)
```

The async twin of template_by_id(): await it. It takes the same arguments, returns the same result, and raises the same errors.

## Parameters

`template_id: int`  
The numeric ID of the template to retrieve, e.g. 7.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Template]`  
A models.Template built from the server's response for the given ID, or

None if no template has that ID (Listmonk answers an unknown ID with HTTP 400).

## Raises

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status other than the 400 it uses for an unknown ID.

`ValidationError`  
If the response is empty or is not valid JSON.

## Examples

``` python
>>> import listmonk
>>> tmpl = await listmonk.template_by_id_async(3)
>>> tmpl.type if tmpl else None
'tx'
```
