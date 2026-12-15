# set_url_base()

Set the base URL of your Listmonk instance for all subsequent calls.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L115-L148)

``` python
set_url_base(url)
```

Each Listmonk instance lives at its own address, for example https://listmonk.somedomain.tech. This must be called before login() and any other API operation. Surrounding whitespace and any trailing slashes are removed.

## Parameters

`url: str`  
The base URL of your instance, including the http:// or https:// scheme but without the /api path segment.

## Raises

`ValidationError`  
If url is empty or whitespace, or if it does not start with the http:// or https:// scheme.

## Examples

``` python
>>> import listmonk
>>> listmonk.set_url_base('https://listmonk.somedomain.tech')
>>> listmonk.login('admin', 'super-secret')
True
```
