# create_template_async()

Create a new template on the Listmonk instance.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3742-L3791)

``` python
create_template_async(
    name,
    body,
    type=None,
    is_default=None,
    subject=None,
    timeout_config=None,
)
```

The async twin of create_template(): await it. It takes the same arguments, returns the same result, and raises the same errors.

A campaign template's body must contain the placeholder {{ template "content" . }} where the rendered campaign content should be injected; one without it is rejected. Other template types (such as 'tx' and 'campaign_visual') have no such requirement.

## Parameters

`name: str`  
The template name. Required; a ValueError is raised if empty.

`body: str`  
The template body markup. Required; for campaign templates it must contain the {{ template "content" . }} placeholder.

`type: Optional[str] = None`  
The template type, e.g. 'campaign' or 'tx' (transactional). When omitted, the body is checked as a campaign template.

`is_default: Optional[bool] = None`  
Whether the new template should become the default for its type.

`subject: Optional[str] = None`  
The default subject line for the template, if any.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`models.Template`  
A models.Template representing the newly created template.

## Raises

`ValueError`  
If name is empty, if body is empty, or if a campaign template's body does not contain the {{ template "content" . }} placeholder.

`OperationNotAllowedError`  
If the base URL has not been set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the response is empty or is not valid JSON.

## Examples

``` python
>>> import listmonk
>>> body = 'Header {{ template "content" . }} Footer'
>>> tmpl = await listmonk.create_template_async(name='Welcome', body=body, type='tx')
>>> tmpl.id
7
```
