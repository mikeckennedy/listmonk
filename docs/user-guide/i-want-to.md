# I want to…

Find the thing you are trying to do, and the table gives you the call that does it and the page that explains it. Calls are written without the `listmonk.` prefix to keep the rows short, and every one assumes your app has already [connected at startup](web-apps.md#give-listmonk-one-home-in-your-app). In async code, use the `_async` twin of each call, awaited: `await block_subscriber_async(sub)`.

## People

| I want to… | Call | Read more |
|----|----|----|
| Add someone who just signed up | `create_subscriber(email, name, list_ids={7}, pre_confirm=True)` | [Subscribers](subscribers.md#creating-one) |
| Sign someone up who might already be in Listmonk | [subscriber_by_email()](../reference/subscriber_by_email.md#listmonk.subscriber_by_email), then [create_subscriber()](../reference/create_subscriber.md#listmonk.create_subscriber) or [update_subscriber()](../reference/update_subscriber.md#listmonk.update_subscriber) | [Recipe](../recipes/signup-form.md) |
| Look someone up by their email | `subscriber_by_email(email)`, which returns `None` if there's no match | [Subscribers](subscribers.md#finding-one) |
| Store my app's data on a person (plan, signup source) | `attribs={...}` on create, or change `sub.attribs` and call `update_subscriber(sub)` | [Subscribers](subscribers.md#changing-one) |
| Change someone's email address | Check `subscriber_by_email(new_email)` is `None` (or the same person), then set `sub.email` and `update_subscriber(sub)` | [Subscribers](subscribers.md#changing-one) |
| Find everyone on the pro plan, or in Portland | `subscribers(query_text="subscribers.attribs->>'plan' = 'pro'")` | [Subscribers](subscribers.md#finding-many) |
| Stop emailing someone who clicked unsubscribe | `block_subscriber(sub)` | [Subscribers](subscribers.md#pausing-unsubscribing-and-deleting) |
| Pause someone's email without unsubscribing them | `disable_subscriber(sub)`, and `enable_subscriber(sub)` to resume | [Subscribers](subscribers.md#pausing-unsubscribing-and-deleting) |
| Take someone back after they unsubscribed | `unblock_subscriber(sub)`; [enable_subscriber()](../reference/enable_subscriber.md#listmonk.enable_subscriber) alone leaves them on no lists | [Subscribers](subscribers.md#pausing-unsubscribing-and-deleting) |
| Erase someone completely (a "forget me" request) | `delete_subscriber(email)` | [Subscribers](subscribers.md#pausing-unsubscribing-and-deleting) |

## Lists

| I want to… | Call | Read more |
|----|----|----|
| Create a list from code | `create_list('Beta testers', optin='single')` | [Lists](lists.md#creating-and-changing-lists) |
| Put many existing people on a list | `add_subscribers_to_lists(subscriber_ids, [list_id])`; it re-confirms anyone who had unsubscribed, so filter them out | [Lists](lists.md#membership) |
| Put someone back on a list they left | `add_subscribers_to_lists([sub.id], [list_id])` | [Lists](lists.md#membership) |
| Keep a list in step with my user table | [subscriber_by_email()](../reference/subscriber_by_email.md#listmonk.subscriber_by_email) per user, then [add_subscribers_to_lists()](../reference/add_subscribers_to_lists.md#listmonk.add_subscribers_to_lists) in batches | [Recipe](../recipes/sync-user-table.md) |
| Unsubscribe someone from one list but leave the others | `add_subscribers_to_lists([sub.id], [list_id], status='unsubscribed')` | [Recipe](../recipes/unsubscribe-link.md) |
| Confirm a double opt-in from my own confirmation page | `confirm_optin(sub.uuid, the_list.uuid)` | [Lists](lists.md#single-and-double-opt-in) |
| Skip the confirmation email because my form already asked | `create_subscriber(..., pre_confirm=True)` | [Lists](lists.md#single-and-double-opt-in) |

## Email

| I want to… | Call | Read more |
|----|----|----|
| Send a password reset | `send_transactional_email(email, tx_template_id, subscriber_mode='fallback', template_data={...})` | [Recipe](../recipes/password-reset.md) |
| Email someone who isn't a subscriber (an invite, a guest's receipt) | `send_transactional_email(..., subscriber_mode='external')` | [Transactional email](transactional-email.md#people-who-are-not-subscribers) |
| Put my data in the email (a name, a reset link) | `template_data={'reset_url': url}`, read in the template as `{{ .Tx.Data.reset_url }}` | [Transactional email](transactional-email.md#where-the-data-goes) |
| Attach a PDF to a receipt | `send_transactional_email(..., attachments=[Path('receipt.pdf')])` | [Recipe](../recipes/receipt-with-pdf.md) |
| Send one email to several people | Pass a list of addresses instead of one string | [Transactional email](transactional-email.md#several-recipients-in-one-call) |
| Send a newsletter to a list | [create_campaign()](../reference/create_campaign.md#listmonk.create_campaign), then [test_campaign()](../reference/test_campaign.md#listmonk.test_campaign), then [start_campaign()](../reference/start_campaign.md#listmonk.start_campaign) | [Recipe](../recipes/newsletter.md) |
| Read the newsletter in my own inbox before it goes out | `test_campaign(campaign_id, ['you@example.com'])` | [Campaigns](campaigns.md#test-before-you-send) |
| Send a newsletter later | `create_campaign(..., send_at=when)`, then `set_campaign_status(id, CampaignStatuses.scheduled)` | [Campaigns](campaigns.md#send-pause-cancel) |
| Stop a newsletter that is sending | `pause_campaign(id)` to resume later, `cancel_campaign(id)` for good | [Campaigns](campaigns.md#send-pause-cancel) |
| Add an image or file to a newsletter | `upload_media(path)`, then `create_campaign(..., media_ids=[media.id])` | [Campaigns](campaigns.md#attachments) |
| Change the look of future newsletters | `set_default_template(template_id)` | [Templates](templates.md#the-default-template) |
| Put an unsubscribe link in every newsletter | `{{ UnsubscribeURL }}` in the campaign template | [Templates](templates.md#the-unsubscribe-link) |
| Send my team a link to review a draft | `campaign_admin_url(campaign_id)` | [Campaigns](campaigns.md#linking-to-the-admin) |

## Running it

| I want to… | Call | Read more |
|----|----|----|
| Connect when my app starts | `set_url_base(url)`, then `login(user, token)`, and check that it returned `True` | [In your web app](web-apps.md#give-listmonk-one-home-in-your-app) |
| Use it from an async view (FastAPI, Quart) | The `_async` twin of any call: `await subscriber_by_email_async(email)` | [Async](async.md) |
| Run several calls at once | `await asyncio.gather(lists_async(), templates_async())` | [Async](async.md#running-calls-side-by-side) |
| Send email without making the visitor wait | FastAPI's `background.add_task(...)`, or a task queue | [In your web app](web-apps.md#fastapi) |
| Check Listmonk is up from my `/health` endpoint | `is_healthy(timeout_config=httpx2.Timeout(timeout=3))` | [In your web app](web-apps.md#a-health-check) |
| Give a slow server more time | `timeout_config=httpx2.Timeout(timeout=60)` on any call | [Errors](error-handling.md#timeouts) |
| Test my app without a real Listmonk | Patch `httpx2.get`, `post`, `put`, and `delete` with a fake (and the same methods on `httpx2.AsyncClient` for async code) | [Testing](testing.md#a-fake-server-in-forty-lines) |
| Know which calls raise and which return `None` or `False` | See the table | [Errors](error-handling.md#calls-that-return-a-value-instead) |
| Fix a 403 Forbidden when looking people up by email | Give the API user's role `subscribers:sql_query` | [Errors](error-handling.md#forbidden-403) |
| Fix an SSL certificate error (a corporate CA) | Install the CA, or set `SSL_CERT_FILE=/path/ca.pem` | [Errors](error-handling.md#ssl-certificate-verification-failed) |
| Call a Listmonk endpoint this client doesn't cover | httpx2 with the same Basic auth, starting from [get_base_url()](../reference/get_base_url.md#listmonk.get_base_url) | [How it works](how-it-works.md#what-the-client-does-not-cover) |
