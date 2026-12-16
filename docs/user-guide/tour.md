# A tour with Jane

Meet Jane. She has just signed up for your app. Over the next few scenes she will get onto a couple of lists, receive a password reset, be sent a newsletter, and eventually (sorry, Jane) be deleted. Each scene builds on the one before and shows the one or two calls that matter; the topic page linked at the end of each scene has the rest.

The tour uses the sync calls. Every one of them except [set_url_base()](../reference/set_url_base.md#listmonk.set_url_base) has an awaitable `_async` twin, such as `await listmonk.login_async(...)`, for async code. See [Async](async.md).

## Scene 1: Knock on the door

Everything starts with two calls: where the server is, and who you are. Authentication is stored at module level, so you do this once at startup and every later call reuses it. Note that [login()](../reference/login.md#listmonk.login) answers with a bool rather than an exception; a `False` means the server said no, or could not be reached at all.

``` python
import listmonk

listmonk.set_url_base('https://yourlistmonkurl.com')

if not listmonk.login('sammy_z', '1234'):
    raise SystemExit('Listmonk rejected the credentials or is unreachable.')

up: bool = listmonk.is_healthy()  # any time you want to check it is still alive
```

More in [Getting started](getting-started.md).

## Scene 2: The guest lists

Lists are how Listmonk segments people: the newsletter, the beta testers, the folks who bought the advanced course. Most are set up once in the admin UI and only read from code, but you can create and reshape them from code too.

``` python
newsletter = listmonk.list_by_id(7)
beta = listmonk.create_list(list_name='Beta testers', description='People trying new features first')
```

More in [Lists and segmentation](lists.md).

## Scene 3: Jane signs up

Creating a subscriber is one call. `pre_confirm=True` tells Listmonk that your app already handled consent, so no double opt-in email goes out. The `attribs` dict is a free-form bag of custom data (a plan name, a signup source) that you can query later.

``` python
jane = listmonk.create_subscriber(
    'jane@example.com', 'Jane Doe', list_ids={newsletter.id}, pre_confirm=True, attribs={'plan': 'free'}
)
```

A week later she upgrades and joins the beta. Updates follow one pattern throughout the library: fetch the model, change what you like, pass it back. The client sends the whole record and returns the server's fresh copy.

``` python
jane = listmonk.subscriber_by_email('jane@example.com')  # None if nobody matches
jane.attribs['plan'] = 'pro'
jane = listmonk.update_subscriber(jane, add_to_lists={beta.id})
```

More in [Subscribers](subscribers.md).

## Scene 4: Dressing it up

Templates are the frame around every message: the header, the footer, the brand colours. There are two kinds, `campaign` and `tx`. A campaign template has one hard rule: the body must contain `{{ template "content" . }}` exactly where the campaign body goes, or the client refuses to create it before a single byte reaches the server. A `tx` template has no such slot, because it is the whole message, filled in from the data you send with it.

``` python
newsletter_frame = listmonk.create_template(
    name='Newsletter',
    body='<header>Our app</header> {{ template "content" . }} <footer>Thanks for reading</footer>',
    type='campaign',
)

reset_email = listmonk.create_template(
    name='Password reset',
    subject='Reset your password',
    body='<p>Hi {{ .Tx.Data.name }}, <a href="{{ .Tx.Data.reset_url }}">reset your password</a>.</p>',
    type='tx',
)
```

More in [Templates](templates.md).

## Scene 5: The password reset that cannot wait

Campaigns go to lists. Transactional email goes to one person, right now, because something just happened: a reset link, a receipt, an invite. You write a `tx` template once (you made `reset_email` in the last scene), then send it with the data that fills in the blanks. Listmonk templates are Go templates, so the data shows up in the template as `{{ .Tx.Data.reset_url }}`, not Jinja.

``` python
ok: bool = listmonk.send_transactional_email(
    'jane@example.com',
    template_id=reset_email.id,
    template_data={'name': 'Jane', 'reset_url': 'https://app.example.com/reset/abc123'},
)
```

Here is the twist. By default Listmonk will only send a transactional email to someone who is already a subscriber. That is fine for Jane, but what about the colleague she just invited, who has no account yet? Pass `subscriber_mode='external'` and Listmonk skips the lookup and sends to anyone. The price is that only `{{ .Subscriber.Email }}` is available inside the template, so anything else it needs has to ride along in `template_data`.

``` python
listmonk.send_transactional_email(
    'sam@example.com',
    template_id=4,  # the ID of an invitation tx template made in Listmonk's editor
    subscriber_mode='external',
    template_data={'inviter': 'Jane', 'invite_url': 'https://app.example.com/invite/xyz789'},
)
```

More, including attachments and a plain-text twin, in [Transactional email](transactional-email.md).

## Scene 6: The newsletter

Now for the bulk send. A campaign is a message aimed at one or more lists, and it has a lifecycle: it is born a draft, it can be scheduled, it runs, it can be paused, and it ends up finished or cancelled. The single most useful thing to know is that creating a campaign does not send it. That is a separate, deliberate step, and there is a test send in between so you can read it in your own inbox first.

``` python
campaign = listmonk.create_campaign(
    name='March newsletter',
    subject='What is new in March',
    body='<p>Three new features, and one we retired.</p>',
    list_ids={newsletter.id},
    template_id=newsletter_frame.id,
)

listmonk.test_campaign(campaign.id, ['you@example.com'])  # each address must already be a subscriber
listmonk.start_campaign(campaign.id)  # draft -> running: now it sends
```

The send goes through Listmonk's dedicated status endpoint, which is why [update_campaign()](../reference/update_campaign.md#listmonk.update_campaign) cannot start a campaign no matter what you set `status` to. More, including scheduling, attachments, and finding campaigns later, in [Campaigns](campaigns.md).

## Scene 7: Jane changes her mind

People pause, people leave, and occasionally people ask to be forgotten entirely. Those are different operations and it matters which one you reach for. Disabling pauses delivery and is reversible. Blocking is the proper unsubscribe: Jane's record stays, so she can never be accidentally re-added by an import, but nothing is sent to her again. If she comes back, unblock her; [enable_subscriber()](../reference/enable_subscriber.md#listmonk.enable_subscriber) alone is not enough, because blocking also unsubscribed her from every list.

``` python
jane = listmonk.disable_subscriber(jane)  # a pause
jane = listmonk.enable_subscriber(jane)

jane = listmonk.block_subscriber(jane)  # the real unsubscribe
jane = listmonk.unblock_subscriber(jane)  # back, and on her lists again
```

And when she asks to be forgotten, deleting erases her as if she had never existed.

``` python
listmonk.delete_subscriber('jane@example.com')
```

More in [Subscribers](subscribers.md#pausing-unsubscribing-and-deleting).

That is the whole tour. Jane has been welcomed, segmented, reset, newslettered, and deleted. From here, [I want to…](i-want-to.md) maps everyday goals to the call that does each, the topic pages go deeper one area at a time, and [Errors and troubleshooting](error-handling.md) covers what happens when something goes wrong.
