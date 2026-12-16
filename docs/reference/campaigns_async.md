# campaigns_async()

Get the campaigns on the server, optionally filtered on the server side.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/impl/__init__.py#L2392-L2466)

``` python
campaigns_async(
    timeout_config=None,
    *,
    query=None,
    statuses=None,
    tags=None,
    include_body=True,
)
```

The async twin of campaigns(): await it. It takes the same arguments, returns the same result, and raises the same errors.

Fetches every matching campaign in a single request (the server is asked for up to one million results per page), so no pagination is required. With no filters this returns every campaign, bodies included.

The filters run on the Listmonk server, so on an instance with many campaigns they shrink the download to just what you asked for. Different filters combine with AND; the values inside `statuses` or `tags` combine with OR.

`query` is a **search, not an exact match**: Listmonk does a full-text and substring search over campaign names and subjects, so `'pb509'` also finds `'pb5090'` and any campaign whose subject contains `pb509`. To find a campaign by its exact name, filter the results yourself (see Examples). Campaign names are not unique in Listmonk, so expect zero, one, or several matches.

## Parameters

`timeout_config: Optional[httpx2.Timeout] = None`  
Optional per-request timeout; defaults to 10 seconds.

`query: Optional[str] = None`  
Optional search text matched against campaign names and subjects (full-text and substring, not exact). Defaults to None (no search).

`statuses: Optional[typing.Iterable[models.CampaignStatuses]] = None`  
Optional campaign statuses to keep, e.g. `[CampaignStatuses.draft, CampaignStatuses.scheduled]`. A campaign in any of them is returned. Defaults to None (any status).

`tags: Optional[typing.Iterable[str]] = None`  
Optional tags to keep, e.g. `['newsletter']`. Defaults to None (any tags).

`include_body: bool = True`  
When False, the server leaves the campaign bodies out of the response, which makes the download much smaller. `body` and `altbody` on the returned campaigns are then empty (`None` or `''`), so don't pass such a campaign to update_campaign_async(), which would save the empty body; fetch it with campaign_by_id_async() first. Defaults to True.

## Returns

`list[models.Campaign]`  
A list of Campaign objects matching every filter given. Returns an

empty list if nothing matches or the instance has no campaigns.

## Raises

`TypeError`  
If `statuses` or `tags` is a single string rather than a collection of them.

`ValueError`  
If a value in `statuses` is not a valid campaign status.

`OperationNotAllowedError`  
If the base URL is not set or you have not logged in.

`httpx2.HTTPStatusError`  
If the server responds with a 4xx or 5xx status.

`ValidationError`  
If the server returns an empty body or invalid JSON.

## Examples

``` python
>>> import listmonk
>>> from listmonk.models import CampaignStatuses
>>> for campaign in await listmonk.campaigns_async():
...     print(campaign.id, campaign.status, campaign.subject)
7 draft Our June Update
>>> drafts = await listmonk.campaigns_async(statuses=[CampaignStatuses.draft], include_body=False)
>>> found = await listmonk.campaigns_async(query='June Newsletter', include_body=False)
>>> matches = [c for c in found if c.name == 'June Newsletter']
>>> [c.id for c in matches]
[7]
```
