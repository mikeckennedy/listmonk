# models.CampaignStatuses

The lifecycle status of a campaign.

Usage

[Source](https://github.com/mikeckennedy/listmonk/blob/main/listmonk/models/__init__.py#L30-L53)

``` python
models.CampaignStatuses()
```

## Attributes

`draft`  
Created but not queued; safe to edit.

`scheduled`  
Will start automatically at the campaign's send_at time.

`running`  
Actively sending to the target lists.

`paused`  
Sending has been halted and can be resumed.

`cancelled`  
Sending was stopped and will not resume.

`finished`  
All messages have been sent.

## Examples

``` python
>>> import listmonk
>>> from listmonk.models import CampaignStatuses
>>> listmonk.set_campaign_status(7, CampaignStatuses.running).status
'running'
```
