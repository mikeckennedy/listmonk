# upload_media_async()

Upload a file to the Listmonk media library.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2131-L2172)

``` python
upload_media_async(
    file,
    filename=None,
    timeout_config=None,
)
```

The async twin of upload_media(): await it. It takes the same arguments, returns the same result, and raises the same errors.

The returned Media object's `id` can be passed to [create_campaign_async()](../reference/create_campaign_async.md#listmonk.create_campaign_async) or [update_campaign_async()](../reference/update_campaign_async.md#listmonk.update_campaign_async) via `media_ids` to attach the file to a campaign.

## Parameters

`file: Path | bytes`  
A Path to a file on disk, or the raw bytes of the file content.

`filename: Optional[str] = None`  
The name to store the file under. Required when `file` is bytes; when `file` is a Path it defaults to the path's file name.

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

## Returns

`models.Media`  
A Media object describing the uploaded file, including its `id`.

## Raises

`ListmonkFileNotFoundError`  
If `file` is a Path that does not point to an existing file.

`ValueError`  
If `file` is bytes and `filename` is not provided.

`TypeError`  
If `file` is neither a Path nor bytes.

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> from pathlib import Path
>>> media = await listmonk.upload_media_async(Path('/path/to/chart.png'))
>>> campaign = await listmonk.create_campaign_async('Report', 'This month in numbers', media_ids=[media.id])
```
