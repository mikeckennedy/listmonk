# template_by_name_async()

Retrieve a single template by its exact name.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3953-L3997)

``` python
template_by_name_async(
    name,
    timeout_config=None,
)
```

The async twin of template_by_name(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Listmonk has no server-side filter for templates, so this fetches them all with templates_async() and matches locally. The match is exact and case-sensitive against `Template.name`; surrounding whitespace is stripped from the `name` argument only. Campaign and transactional (`tx`) templates are both searched, so check `.type` if you need one kind.

Listmonk lets two templates share a name. Rather than guess which one you meant, this raises ValidationError listing the matching IDs; rename one of them, or use template_by_id_async().

## Parameters

`name: str`  
The template's name, e.g. `'Welcome Email'`. Required.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Template]`  
The matching models.Template, or None if no template has that name.

## Raises

`ValueError`  
If `name` is empty or only whitespace.

`ValidationError`  
If more than one template has that name, or if the server returns an empty body or invalid JSON.

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

## Examples

``` python
>>> import listmonk
>>> tmpl = await listmonk.template_by_name_async('Welcome Email')
>>> tmpl.id if tmpl else None
3
```
