# create_campaign_async()

Create a new campaign with the given parameters.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2780-L2868)

``` python
create_campaign_async(
    name,
    subject,
    list_ids=None,
    from_email=None,
    campaign_type=None,
    content_type=None,
    body=None,
    alt_body=None,
    send_at=None,
    messenger=None,
    template_id=None,
    tags=None,
    headers=None,
    media_ids=None,
    timeout_config=None,
)
```

The async twin of create_campaign(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Name and subject are required; all other fields fall back to defaults (for example, `list_ids` defaults to the single list {1} and `from_email` falls back to the instance settings when omitted).

## Parameters

`name: str`  
The internal name of the campaign. Required.

`subject: str`  
The email subject line. Required.

`list_ids: Optional[set[int]] = None`  
A set of list IDs to send the campaign to. Defaults to {1}.

`from_email: Optional[str] = None`  
The 'From' address for campaign emails, either a bare address or the `Name <address>` form; sent as written apart from surrounding whitespace. Defaults to the instance setting when not provided.

`campaign_type: Optional[str] = None`  
The campaign type, 'regular' or 'optin'.

`content_type: Optional[str] = None`  
The body format: 'richtext', 'html', 'markdown', or 'plain'.

`body: Optional[str] = None`  
The campaign body in the configured content type.

`alt_body: Optional[str] = None`  
The optional plain-text alternative body for multipart HTML emails.

`send_at: Optional[datetime.datetime] = None`  
Optional time for the campaign to start. Setting it does not schedule the campaign: it stays a draft until you move it to `CampaignStatuses.scheduled` with [set_campaign_status_async()](../reference/set_campaign_status_async.md#listmonk.set_campaign_status_async).

`messenger: Optional[str] = None`  
The delivery channel, usually 'email'.

`template_id: Optional[int] = None`  
The ID of the template used to render the campaign.

`tags: Optional[list[str]] = None`  
A list of tags to attach to the campaign.

`headers: Optional[list[dict[str, Optional[str]]]] = None`  
A list of custom email headers, each a single-entry dict.

`media_ids: Optional[list[int]] = None`  
The IDs of uploaded media files (from [upload_media_async()](../reference/upload_media_async.md#listmonk.upload_media_async)) to attach to the campaign.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`models.Campaign`  
A Campaign object with the full details of the newly created campaign.

## Raises

`ValueError`  
If `name` or `subject` is empty after stripping.

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> campaign = await listmonk.create_campaign_async(
...     name='June Newsletter',
...     subject='Our June Update',
...     list_ids={1, 2},
...     content_type='html',
...     body='<h1>Hello</h1>',
... )
>>> campaign.id
7
```
