# Send a newsletter from code

Create, attach, test, then start. Keep yourself on a private staff list so the test send always has a known subscriber to go to.

``` python
from pathlib import Path

import listmonk

NEWSLETTER = 7
STAFF = ['you@example.com']


def send_newsletter(subject: str, markdown_body: str, chart: Path) -> int:
    media = listmonk.upload_media(chart)
    campaign = listmonk.create_campaign(
        name=subject,
        subject=subject,
        list_ids={NEWSLETTER},
        content_type='markdown',
        body=markdown_body,
        media_ids=[media.id],
    )
    listmonk.test_campaign(campaign.id, STAFF)
    input(f'Test sent to {STAFF}. Press Enter to send campaign {campaign.id} to the list...')
    listmonk.start_campaign(campaign.id)
    return campaign.id
```

Swap the `input()` for whatever approval step fits your workflow. To schedule instead of sending now, pass `send_at=` to [create_campaign()](../reference/create_campaign.md#listmonk.create_campaign) and move the campaign to `CampaignStatuses.scheduled` with [set_campaign_status()](../reference/set_campaign_status.md#listmonk.set_campaign_status). See [Campaigns](../user-guide/campaigns.md).

Like every recipe, this assumes your app [connected to Listmonk at startup](../user-guide/web-apps.md#give-listmonk-one-home-in-your-app). In async code, await the `_async` twin of each call; see [Async](../user-guide/async.md).
