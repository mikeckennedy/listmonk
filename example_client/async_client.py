"""The async twin of client.py: the main flows, run with the _async functions against a real Listmonk.

It reads the same settings.json as client.py, and like it, creates and deletes a subscriber,
a list, a campaign, and a template as it goes. Run it against a staging instance.
"""

import asyncio
import json
from pathlib import Path

import listmonk

file: Path = Path(__file__).parent / 'settings.json'

settings = {}
if file.exists():
    settings = json.loads(file.read_text())

url: str = settings.get('base_url', '').strip('/') or input('Enter the base URL for your instance: ')
user: str = settings.get('username') or input('Enter the username for Listmonk: ')
password: str = settings.get('password') or input('Enter the password for Listmonk: ')
test_list_id: int = int(settings.get('test_list_id') or input('Enter the ID for a test list with subscribers: '))


async def main() -> None:
    listmonk.set_url_base(url)  # Makes no request, so it has no async twin.
    print(f'Base url: {listmonk.get_base_url()}', flush=True)

    if not await listmonk.login_async(user, password):
        raise SystemExit('Login failed: check your username/password and base URL.')
    print('Logged in successfully', flush=True)
    print(f'API Healthy?: {await listmonk.is_healthy_async()}', flush=True)
    print(f'Verify login: {await listmonk.verify_login_async()}', flush=True)
    print()

    # Independent reads run side by side: the wait is the slowest one, not the sum.
    lists, templates, campaigns, the_list = await asyncio.gather(
        listmonk.lists_async(),
        listmonk.templates_async(),
        listmonk.campaigns_async(include_body=False),
        listmonk.list_by_id_async(test_list_id),
    )
    print(f'{len(lists):,} lists, {len(templates):,} templates, {len(campaigns):,} campaigns.', flush=True)
    print(f'List by ID: {the_list}', flush=True)

    subscribers = await listmonk.subscribers_async(list_id=test_list_id)
    print(f'{len(subscribers):,} subscribers on the test list', flush=True)
    print()

    await subscriber_round_trip(the_list)
    await list_round_trip()
    await campaign_round_trip()
    await template_round_trip()


async def subscriber_round_trip(the_list: listmonk.models.MailingList) -> None:
    email = 'deletable_async_user@mkennedy.domain'
    if existing := await listmonk.subscriber_by_email_async(email):
        await listmonk.delete_subscriber_async(existing.email)

    subscriber = await listmonk.create_subscriber_async(
        email, 'Deletable Async Mkennedy', {test_list_id}, pre_confirm=True, attribs={'rating': 1}
    )
    print(f'Created subscriber: {subscriber.email} (id {subscriber.id})', flush=True)

    by_id, by_uuid = await asyncio.gather(
        listmonk.subscriber_by_id_async(subscriber.id),
        listmonk.subscriber_by_uuid_async(subscriber.uuid or ''),
    )
    print(f'Found by id: {by_id is not None}, by uuid: {by_uuid is not None}', flush=True)

    subscriber.attribs['rating'] = 7
    updated = await listmonk.update_subscriber_async(subscriber, add_to_lists={the_list.id})
    print(f'Updated rating: {updated.attribs.get("rating") if updated else None}', flush=True)

    if updated:
        blocked = await listmonk.block_subscriber_async(updated)
        print(f'Blocked: {blocked.status if blocked else None}', flush=True)
        if blocked:
            unblocked = await listmonk.unblock_subscriber_async(blocked)
            print(f'Unblocked: {unblocked.status if unblocked else None}', flush=True)

    print(f'Deleted subscriber: {await listmonk.delete_subscriber_async(email)}', flush=True)
    print()


async def list_round_trip() -> None:
    new_list = await listmonk.create_list_async('Example Async Temp List', list_type='private', optin='single')
    print(f'Created list: {new_list.name} (id {new_list.id})', flush=True)

    renamed = await listmonk.update_list_async(new_list.id, list_name='Renamed Async Temp List')
    print(f'Renamed list: {renamed.name}', flush=True)

    print(f'Deleted list: {await listmonk.delete_list_async(new_list.id)}', flush=True)
    print()


async def campaign_round_trip() -> None:
    campaign = await listmonk.create_campaign_async(
        name='Example Async Temp Campaign',
        subject='Hello from the async example client',
        list_ids={test_list_id},
        content_type='html',
        body='<p>Hi there!</p>',
    )
    print(f'Created campaign: {campaign.name} (id {campaign.id})', flush=True)

    preview = await listmonk.campaign_preview_by_id_async(campaign.id)
    print(f'Campaign preview is {len(preview.preview or "")} characters of HTML.', flush=True)

    fetched = await listmonk.campaign_by_id_async(campaign.id)
    if fetched:
        fetched.subject = 'An even better subject'
        updated = await listmonk.update_campaign_async(fetched)
        print(f'Updated campaign subject: {updated.subject if updated else None}', flush=True)

    print(f'Deleted campaign: {await listmonk.delete_campaign_async(campaign.id)}', flush=True)
    print()


async def template_round_trip() -> None:
    tmpl = await listmonk.create_template_async(
        name='Example Async Temp Template',
        body='<header>Example</header> {{ template "content" . }} <footer>Bye!</footer>',
        type='campaign',
    )
    print(f'Created template: {tmpl.name} (id {tmpl.id})', flush=True)

    preview = await listmonk.template_preview_by_id_async(tmpl.id)
    print(f'Template preview is {len(preview.preview or "")} characters of HTML.', flush=True)

    fetched = await listmonk.template_by_id_async(tmpl.id)
    if fetched:
        fetched.name = 'Renamed Async Temp Template'
        await listmonk.update_template_async(fetched)

    print(f'Deleted template: {await listmonk.delete_template_async(tmpl.id)}', flush=True)


if __name__ == '__main__':
    asyncio.run(main())
