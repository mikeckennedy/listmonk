# set_default_template_async()

Mark the given template as the default for its type.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L4319-L4358)

``` python
set_default_template_async(
    template_id,
    timeout_config=None,
)
```

The async twin of set_default_template(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The template is first looked up by ID; if it does not exist, the default is not changed and False is returned.

## Parameters

`template_id: int`  
The numeric ID of the template to set as default. Required.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`bool`  
True if the default was set successfully. False if no template with the

given ID exists.

## Raises

`ValueError`  
If template_id is falsy (e.g. 0).

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the response is empty or is not valid JSON.

## Examples

``` python
>>> import listmonk
>>> await listmonk.set_default_template_async(3)
True
```
