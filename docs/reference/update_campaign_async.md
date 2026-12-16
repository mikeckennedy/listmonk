# update_campaign_async()

Update an existing campaign with the provided campaign information.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L3062-L3113)

``` python
update_campaign_async(
    campaign,
    media_ids=None,
    timeout_config=None,
)
```

The async twin of update_campaign(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The campaign's target lists are normalized to their IDs before sending, and a `send_at` value already in the past is dropped so the update does not fail on a stale scheduled time (Listmonk then moves a `scheduled` campaign back to `draft`). This call cannot otherwise change the campaign's status; use set_campaign_status_async() for that. After the update succeeds, the campaign is re-fetched from the server and returned.

## Parameters

`campaign: models.Campaign`  
The Campaign object containing the updated information. Must have a valid `id`.

`media_ids: Optional[list[int]] = None`  
The IDs of uploaded media files (from [upload_media_async()](../reference/upload_media_async.md#listmonk.upload_media_async)) to attach to the campaign. When omitted (None), the campaign's existing attachments are kept; pass an empty list to remove all attachments.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`Optional[models.Campaign]`  
The updated Campaign object as freshly fetched from the server, or None

if the campaign can no longer be found after the update.

## Raises

`ValueError`  
If `campaign` is None or has no `id`.

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the follow-up fetch returns an empty or invalid JSON response.

## Examples

``` python
>>> import listmonk
>>> campaign = await listmonk.campaign_by_id_async(7)
>>> campaign.subject = 'An even better subject'
>>> (await listmonk.update_campaign_async(campaign)).subject
'An even better subject'
```
