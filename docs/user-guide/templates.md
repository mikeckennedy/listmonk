# Templates

A template is the frame around every message: the header, the footer, the logo, the colours, the unsubscribe link. Campaigns are rendered inside a campaign template, transactional emails inside a `tx` template. You usually design them in Listmonk's editor, but creating and maintaining them from code is useful when you deploy the same look to several instances or keep your templates in version control.

Every call on this page has an awaitable `_async` twin, such as `await listmonk.create_template_async(...)`, for async code. See [Async](async.md).

## The one rule

A campaign template's body must contain the placeholder `{{ template "content" . }}` exactly where the message goes. Listmonk renders the campaign body into that spot. [`create_template()`](../reference/create_template.md) checks for it, allowing any spacing inside the braces as the server does, and raises `ValueError` before sending anything if it is missing. A template created without a `type` is checked as a campaign template. Transactional (`tx`) templates have no such slot: the template is the whole message, filled in from the data sent with it, so the check does not apply to them. Nor does it apply to `campaign_visual` templates, the ones Listmonk's visual editor makes.

``` python
body = """
<html><body>
  <header><img src="https://example.com/logo.png" alt="Example"></header>
  {{ template "content" . }}
  <footer><a href="{{ UnsubscribeURL }}">Unsubscribe</a></footer>
</body></html>
"""
tmpl = listmonk.create_template(name='Brand frame', body=body, type='campaign')
```

Templates use Go's template syntax, so it is `{{ .Subscriber.FirstName }}` and `{{ template "content" . }}`, not Jinja's `{% %}` blocks. The [Listmonk templating docs](https://listmonk.app/docs/templating/) list the functions and fields available.

## Campaign templates and transactional templates

Pass `type='campaign'` or `type='tx'`. A campaign template wraps the campaign body. A `tx` template wraps a transactional message and can carry its own subject line:

``` python
reset = listmonk.create_template(
    name='Password reset',
    subject='Your reset code',
    body='<p>Hi {{ .Subscriber.FirstName }}, your code is {{ .Tx.Data.reset_code }}.</p>',
    type='tx',
)
```

The `tx` template's ID is what you pass to [`send_transactional_email()`](../reference/send_transactional_email.md); a campaign template's ID is what you pass to [`create_campaign()`](../reference/create_campaign.md). They are not interchangeable.

## The unsubscribe link

Every campaign needs a way out, and Listmonk has one built in. Put `{{ UnsubscribeURL }}` in your campaign template, usually in the footer:

``` html
<footer>
  <a href="{{ UnsubscribeURL }}">Unsubscribe</a>
</footer>
```

Listmonk fills in a link unique to each subscriber and campaign. It leads to Listmonk's own unsubscribe page, which takes the person off that campaign's lists. If "Allow blocklisting" is on in Listmonk's privacy settings, the page also offers to block all future email, which is the same as [`block_subscriber()`](../reference/block_subscriber.md). Turn on the `List-Unsubscribe` header setting there too, and many mail clients show their own unsubscribe button that uses the same link. `{{ ManageURL }}` is the related link to a page where people manage their lists themselves.

These are campaign functions; a `tx` template has no campaign to unsubscribe from. If you would rather keep unsubscribing inside your own app, link to your page instead and use the [unsubscribe recipe](../recipes/unsubscribe-link.md).

## Reading and previewing

``` python
for tmpl in listmonk.templates():
    print(tmpl.id, tmpl.type, tmpl.name, tmpl.is_default)

tmpl = listmonk.template_by_id(3)  # Template or None
tmpl = listmonk.template_by_name('Welcome Email')  # Template or None
html = listmonk.template_preview_by_id(3).preview
```

[`templates()`](../reference/templates.md) returns both kinds in one request. [`template_by_name()`](../reference/template_by_name.md) matches the name exactly (case-sensitive, surrounding spaces in your argument ignored) across both kinds; Listmonk lets two templates share a name, and rather than guess it raises [ValidationError](../reference/errors.ValidationError.md#listmonk.errors.ValidationError) listing their IDs. [`template_preview_by_id()`](../reference/template_preview_by_id.md) renders the template with lorem-ipsum sample content so you can check the frame without sending anything.

## Updating

``` python
tmpl = listmonk.template_by_id(3)
tmpl.body = tmpl.body.replace('2025', '2026')
tmpl = listmonk.update_template(tmpl)
```

[`update_template()`](../reference/update_template.md) sends the name, subject, body, and type and returns the re-fetched template. It does not change the default flag; that is a separate call. Note that the placeholder check runs on create only, so keep `{{ template "content" . }}` in a campaign template's body when you edit it, or the server will reject the update.

## The default template

``` python
listmonk.set_default_template(3)  # True, or False if there is no template 3
```

[`set_default_template()`](../reference/set_default_template.md) marks a template as the default for its type. A campaign created with `template_id=None` renders with the default campaign template, so this is how you change the look of every campaign created afterwards that does not pick one explicitly. Campaigns that already exist keep the template they were created with.

## Deleting

``` python
listmonk.delete_template(3)  # True, or False if it did not exist
```

Listmonk refuses to delete the default template for a type, which comes back as an `httpx2.HTTPStatusError`; make another template the default first.
