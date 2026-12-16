# A tour with Jane

Meet Jane. She has just signed up for your app. Over the next few scenes she will get onto a couple of lists, receive a password reset, be sent a newsletter, and eventually (sorry, Jane) be deleted. Each scene builds on the one before, and by the end you will have touched most of the library.

## Scene 1: Knock on the door

Everything starts with two calls: where the server is, and who you are. Authentication is stored at module level, so you do this once at startup and every later call reuses it. Note that [login()](../reference/login.md#listmonk.login) answers with a bool rather than an exception; a `False` means the server said no, or could not be reached at all.

``` python
import pathlib
import listmonk
from listmonk.models import MailingList, Subscriber

listmonk.set_url_base('https://yourlistmonkurl.com')

if not listmonk.login('sammy_z', '1234'):
    raise SystemExit('Listmonk rejected the credentials or is unreachable.')

valid: bool = listmonk.verify_login()

# Is it alive and working?
up: bool = listmonk.is_healthy()
```

## Scene 2: The guest lists

Lists are how Listmonk segments people: the newsletter, the beta testers, the folks who bought the advanced course. You can create and reshape them from code, or just read the ones already set up in the admin UI.

``` python
# Create, update, and delete lists
new_list: MailingList = listmonk.create_list(list_name='my_new_list')
listmonk.update_list(list_id=new_list.id, description='Updated description')
listmonk.delete_list(new_list.id)

# Read data about your lists
lists: list[MailingList] = listmonk.lists()
the_list: MailingList = listmonk.list_by_id(list_id=7)
```

## Scene 3: Jane signs up

Creating a subscriber is one call. `pre_confirm=True` tells Listmonk that your app already handled consent, so no double opt-in email goes out. The `attribs` dict is a free-form bag of custom data (a plan name, a signup source, a rating) that you can query later. Once Jane exists you can find her again by email, ID, or UUID; each of those returns `None` rather than raising when nobody matches.

``` python
# Various ways to access existing subscribers
subscribers: list[Subscriber] = listmonk.subscribers(list_id=9)

subscriber: Subscriber | None = listmonk.subscriber_by_email('testuser@some.domain')
subscriber: Subscriber | None = listmonk.subscriber_by_id(2001)
subscriber: Subscriber | None = listmonk.subscriber_by_uuid('f6668cf0-1c...')

# Create a new subscriber
new_subscriber = listmonk.create_subscriber(
    'testuser@some.domain', 'Jane Doe', {1, 7, 9}, pre_confirm=True, attribs={'rating': 5}
)
```

Updates follow one pattern throughout the library: fetch the model, change what you like, pass it back. The client sends the whole record and returns the server's fresh copy. List membership is worked out as "what she has now, minus the removals, plus the additions". Her global status (enabled, disabled, or blocklisted) stays whatever it already was unless you say otherwise.

``` python
# Change the email, custom rating, and add to lists 4 & 6, remove from 5.
subscriber.email = 'newemail@some.domain'
subscriber.attribs['rating'] = 7
subscriber = listmonk.update_subscriber(subscriber, {4, 6}, {5})

# Bulk-add existing subscribers to lists in one call
listmonk.add_subscribers_to_lists([2001, 2002], [4, 6])

# Confirm single-opt-ins via the API (e.g. for when you manage that on your platform)
listmonk.confirm_optin(subscriber.uuid, the_list.uuid)
```

## Scene 4: Jane changes her mind

People pause, people leave, and occasionally people ask to be forgotten entirely. Those are three different operations and it matters which one you reach for. Disabling pauses delivery and is reversible. Blocking is the proper unsubscribe: Jane's record stays, so she can never be accidentally re-added by an import, but nothing is sent to her again. If she changes her mind back, unblock her; [enable_subscriber()](../reference/enable_subscriber.md#listmonk.enable_subscriber) alone is not enough, because blocking also unsubscribed her from every list. Deleting erases her as if she had never existed.

``` python
# Disable then re-enable a subscriber
subscriber = listmonk.disable_subscriber(subscriber)
subscriber = listmonk.enable_subscriber(subscriber)

# Block (unsubscribe) them
subscriber = listmonk.block_subscriber(subscriber)

# Undo a block: re-enable them and resubscribe them to their lists
# (or pass list_ids=[...] to choose the lists)
subscriber = listmonk.unblock_subscriber(subscriber)

# Fully delete them from your system
listmonk.delete_subscriber(subscriber.email)
```

## Scene 5: The password reset that cannot wait

Campaigns go to lists. Transactional email goes to one person, right now, because something just happened: a reset code, a receipt, an invite. You write a `tx` template in Listmonk once, then send it with the data that fills in the blanks. Listmonk templates are Go templates, so the merge data shows up in the template as `{{ .Tx.Data.reset_code }}`, not Jinja.

``` python
# Send an individual, transactional email (e.g. password reset)
to_email = 'testuser@some.domain'
from_email = 'app@your.domain'
template_id = 3  # *TX* template ID from listmonk
template_data = {'full_name': 'Test User', 'reset_code': 'abc123'}

status: bool = listmonk.send_transactional_email(
    to_email, template_id, from_email=from_email, template_data=template_data, content_type='html'
)

# Optional plaintext fallback for multipart HTML emails.
status = listmonk.send_transactional_email(
    to_email,
    template_id,
    from_email=from_email,
    template_data=template_data,
    content_type='html',
    altbody='Plaintext order summary for mail clients that prefer text.',
)

# You can also add one or multiple attachments with transactional mails
attachments = [pathlib.Path('/path/to/your/file1.pdf'), pathlib.Path('/path/to/your/file2.png')]

status: bool = listmonk.send_transactional_email(
    to_email,
    template_id,
    from_email=from_email,
    template_data=template_data,
    attachments=attachments,
    content_type='html',
    altbody='Plaintext fallback body',
)
```

Here is the twist. By default Listmonk will only send a transactional email to someone who is already a subscriber. That is fine for Jane, but what about the colleague she just invited, who has no account yet? Pass `subscriber_mode='external'` and Listmonk skips the lookup and sends to anyone. The price is that only `{{ .Subscriber.Email }}` is available inside the template, so anything else it needs has to ride along in `template_data`.

``` python
# By default the recipient must already be a subscriber. To email anyone at all
# (password resets, invites, receipts) use subscriber_mode='external'; in that mode
# only {{ .Subscriber.Email }} is available in the template, so pass everything
# else via template_data and read it as {{ .Tx.Data.<key> }}.
listmonk.send_transactional_email(
    'stranger@some.domain',
    template_id,
    subscriber_mode='external',
    template_data={'name': 'Sam', 'reset_code': 'abc123'},
)

# Several recipients in one call: pass a list of addresses instead of one string.
listmonk.send_transactional_email(['one@some.domain', 'two@some.domain'], template_id, subscriber_mode='external')
```

## Scene 6: The newsletter

Now for the bulk send. A campaign is a message aimed at one or more lists, and it has a life cycle: it is born a draft, it can be scheduled, it runs, it can be paused, and it ends up finished or cancelled. The single most useful thing to know is that creating a campaign does not send it. That is a separate, deliberate step, and there is a test send in between so you can read it in your own inbox first.

Attachments for campaigns are a two-step dance: upload the file to Listmonk's media library, then reference its ID. A default Listmonk install only accepts image extensions in the media library, which you can widen in its settings.

``` python
# Access existing campaigns
from listmonk.models import Campaign, CampaignStatuses
from datetime import datetime, timedelta

campaigns: list[Campaign] = listmonk.campaigns()
campaign: Campaign | None = listmonk.campaign_by_id(15)

# Filter on the server: query is a substring search over names and subjects (not an
# exact match); statuses and tags narrow it further. include_body=False skips the bodies.
drafts: list[Campaign] = listmonk.campaigns(
    query='newsletter', statuses=[CampaignStatuses.draft], tags=['weekly'], include_body=False
)
exact = [c for c in drafts if c.name == 'Weekly newsletter']

# Link straight to a campaign in the Listmonk admin UI (no network call)
url: str = listmonk.campaign_admin_url(15)

# Upload media and create a campaign with attachments. A default Listmonk install only
# accepts image extensions here; widen Settings > Media > Upload extensions for others.
media = listmonk.upload_media(pathlib.Path('/path/to/chart.png'))
# Or upload from bytes: media = listmonk.upload_media(png_bytes, filename="chart.png")

listmonk.create_campaign(
    name='This is my Great Campaign!',
    subject="You won't believe this!",
    body='<p>Some Insane HTML!</p>',  # Optional
    alt_body='Some Insane TXT!',  # Optional
    send_at=datetime.now() + timedelta(hours=1),  # Optional; still a draft until scheduled (below)
    template_id=5,  # Optional; defaults to None (server uses its default template)
    list_ids={1, 2},  # Optional; defaults to {1}
    tags=['good', 'better', 'best'],  # Optional
    media_ids=[media.id],  # Optional, attach uploaded media
)

# Update A Campaign
campaign_to_update: Campaign | None = listmonk.campaign_by_id(15)
campaign_to_update.name = 'More Elegant Name'
campaign_to_update.subject = 'Even More Clickbait!!'
campaign_to_update.body = "<p>There's a lot more we need to say so we're updating this programmatically!"
campaign_to_update.altbody = "There's a lot more we need to say so we're updating this programmatically!"
campaign_to_update.lists = [{'id': 3}, {'id': 4}]  # target lists, by ID

# Existing attachments are kept on update; pass media_ids=[...] to change them
# (or media_ids=[] to remove them all).
listmonk.update_campaign(campaign_to_update)

# Preview Campaign
preview = listmonk.campaign_preview_by_id(15)
print(preview.preview)
```

The send itself goes through Listmonk's dedicated status endpoint, which is why [update_campaign()](../reference/update_campaign.md#listmonk.update_campaign) cannot start a campaign no matter what you set `status` to. Test first (every test address must already be a subscriber, or the server refuses with a 400), then start.

``` python
# Creating a campaign does not send it. Send a test copy to yourself first (each
# address must already be a subscriber), then start it. update_campaign() cannot
# change the status; these calls use Listmonk's dedicated status endpoint.
listmonk.test_campaign(15, ['you@your.domain'])
listmonk.start_campaign(15)  # draft -> running; the same as set_campaign_status(15, CampaignStatuses.running)
# ...or, instead of starting it now, schedule it: it starts itself at its send_at time.
# listmonk.set_campaign_status(15, CampaignStatuses.scheduled)
listmonk.pause_campaign(15)  # running -> paused; resume with start_campaign()
listmonk.cancel_campaign(15)  # stop for good

# Delete a Campaign (by its numeric ID)
listmonk.delete_campaign(15)
```

## Scene 7: Dressing it up

Templates are the frame around every message: the header, the footer, the brand colours. There are two kinds, `campaign` and `tx`. A campaign template has one hard rule: the body must contain `{{ template "content" . }}` exactly where the campaign body goes, or the client refuses to create it before a single byte reaches the server. A `tx` template has no such slot, because it is the whole message, filled in from the data you send with it.

``` python
# Access existing Templates
from listmonk.models import Template

templates: list[Template] = listmonk.templates()
template: Template | None = listmonk.template_by_id(2)
template: Template | None = listmonk.template_by_name('Welcome Email')  # exact, case-sensitive

# Create a new Template for Campaigns
new_template = listmonk.create_template(
    name='NEW TEMPLATE',
    body='<p>Some Insane HTML! {{ template "content" . }} </p>',
    type='campaign',
)

# Update A Template
new_template.name = "Bob's Great Template"
listmonk.update_template(new_template)

# Mark a template as the default for its type
listmonk.set_default_template(new_template.id)

# Delete a Template
listmonk.delete_template(3)

# Preview Template
preview = listmonk.template_preview_by_id(3)
print(preview.preview)

# Create a new template for Transactional Emails
# (a tx template is the whole message, so it needs no {{ template "content" . }} placeholder)
new_tx_template = listmonk.create_template(
    name='NEW TX TEMPLATE',
    subject='Your Transactional Email Subject',
    body='<p>Hi {{ .Subscriber.FirstName }}! Your order {{ .Tx.Data.order_id }} has shipped.</p>',
    type='tx',
)
```

That is the whole tour. Jane has been welcomed, segmented, reset, newslettered, and deleted, and you have seen every corner of the library that matters. From here, [I want to…](i-want-to.md) maps everyday goals to the call that does each, the topic pages go deeper one area at a time, and [Errors and troubleshooting](error-handling.md) covers what happens when something goes wrong.
