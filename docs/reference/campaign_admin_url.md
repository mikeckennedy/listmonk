# campaign_admin_url()

Build the link to a campaign's page in the Listmonk admin UI.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L1375-L1405)

``` python
campaign_admin_url(campaign_id)
```

This is a pure helper: it makes no network call and does not check that the campaign exists. It needs only the base URL from set_url_base(), not a login, so it works before (or without) logging in.

## Parameters

`campaign_id: int`  
The campaign's numeric ID, e.g. 183. Must be a positive int.

## Returns

`str`  
The absolute admin URL, e.g. `'https://listmonk.example.com/admin/campaigns/183'`.

## Raises

`ValueError`  
If `campaign_id` is not a positive int (a `bool` is refused too).

`OperationNotAllowedError`  
If the base URL has not been set.

## Examples

``` python
>>> import listmonk
>>> listmonk.set_url_base('https://listmonk.example.com')
>>> listmonk.campaign_admin_url(183)
'https://listmonk.example.com/admin/campaigns/183'
```
