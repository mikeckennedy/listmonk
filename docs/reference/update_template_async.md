# update_template_async()

Update an existing template on the Listmonk instance.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L4224-L4274)

``` python
update_template_async(
    template,
    timeout_config=None,
)
```

The async twin of update_template(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The template's name, subject, body, and type are sent in the update; the is_default flag is not changed by this call (use set_default_template_async for that). After the update succeeds, the template is re-fetched and returned.

## Parameters

`template: models.Template`  
The models.Template to update. Must be non-None and have an id.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Template]`  
A freshly fetched models.Template reflecting the saved changes.

## Raises

`ValueError`  
If template is None or has no id.

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the re-fetch response is empty or is not valid JSON.

## Examples

``` python
>>> import listmonk
>>> tmpl = await listmonk.template_by_id_async(3)
>>> tmpl.name = 'Welcome v2'
>>> (await listmonk.update_template_async(tmpl)).name
'Welcome v2'
```
