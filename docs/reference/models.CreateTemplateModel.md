# models.CreateTemplateModel

The payload used to create a new template.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L393-L415)

``` python
models.CreateTemplateModel()
```

## Attributes

`name: Optional[str]`  
The template name.

`subject: Optional[str]`  
The default subject line for the template, if any.

`body: Optional[str]`  
The template body markup.

`type: Optional[str]`  
The template type, e.g. `campaign` or `tx` (transactional).

`is_default: Optional[bool]`  
Whether the new template should become the default for its type. Defaults to `False`.

## Examples

``` python
>>> from listmonk.models import CreateTemplateModel
>>> payload = CreateTemplateModel(name='Welcome', body='Hi {{ template "content" . }}', type='tx')
>>> payload.model_dump()['is_default']
False
```
