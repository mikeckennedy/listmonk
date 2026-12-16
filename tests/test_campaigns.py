"""Tests for campaign operations through the public API."""

import datetime
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest
from conftest import BASE_URL
from factories import campaign_json, page_json

import listmonk
from listmonk import models
from listmonk.errors import OperationNotAllowedError

pytestmark = pytest.mark.usefixtures('logged_in')


def test_campaigns_returns_all_campaigns(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([campaign_json(), campaign_json(id=8, name='Promo')]))

    result = listmonk.campaigns()

    assert [c.id for c in result] == [7, 8]
    assert all(isinstance(c, models.Campaign) for c in result)


def query_lists(url: str) -> dict[str, list[str]]:
    """Every query parameter of a URL, keeping repeated keys (RecordedRequest.params keeps only the last)."""
    return parse_qs(urlsplit(url).query)


def test_campaigns_without_filters_sends_only_the_paging_parameters(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([campaign_json()]))

    listmonk.campaigns()

    assert fake_server.last_request.url == f'{BASE_URL}/api/campaigns?page=1&per_page=1000000'


def test_campaigns_still_accepts_the_timeout_positionally(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([campaign_json()]))

    result = listmonk.campaigns(httpx2.Timeout(timeout=30))

    assert [c.id for c in result] == [7]
    assert fake_server.last_request.url == f'{BASE_URL}/api/campaigns?page=1&per_page=1000000'


def test_campaigns_sends_every_filter_to_the_server(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([campaign_json()]))

    listmonk.campaigns(
        query='June Newsletter',
        statuses=[models.CampaignStatuses.draft, models.CampaignStatuses.scheduled],
        tags=['newsletter', 'monthly'],
        include_body=False,
    )

    assert query_lists(fake_server.last_request.url) == {
        'page': ['1'],
        'per_page': ['1000000'],
        'query': ['June Newsletter'],
        'status': ['draft', 'scheduled'],
        'tags': ['newsletter', 'monthly'],
        'no_body': ['true'],
    }


def test_campaigns_url_encodes_filter_values(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([]))

    listmonk.campaigns(query="Q&A: 50% off #1 'deal'", tags=['a&b=c', 'news letter'])

    url = fake_server.last_request.url
    # The raw characters never reach the URL unescaped, so they cannot start a new parameter.
    assert '&b=c' not in url
    assert ' ' not in url
    assert '#' not in url
    assert query_lists(url)['query'] == ["Q&A: 50% off #1 'deal'"]
    assert query_lists(url)['tags'] == ['a&b=c', 'news letter']


def test_campaigns_accepts_any_iterable_of_filters(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([]))
    wanted = [models.CampaignStatuses.running, models.CampaignStatuses.paused]

    listmonk.campaigns(statuses=(s for s in wanted), tags={'solo'})

    params = query_lists(fake_server.last_request.url)
    assert params['status'] == ['running', 'paused']
    assert params['tags'] == ['solo']


def test_campaigns_treats_empty_filters_as_no_filter(fake_server):
    fake_server.respond('GET', '/api/campaigns', json=page_json([]))

    listmonk.campaigns(query='', statuses=[], tags=[], include_body=True)

    assert fake_server.last_request.url == f'{BASE_URL}/api/campaigns?page=1&per_page=1000000'


@pytest.mark.parametrize(
    'kwargs',
    [
        {'statuses': models.CampaignStatuses.draft},
        {'statuses': 'draft'},
        {'tags': 'newsletter'},
    ],
)
def test_campaigns_refuses_a_single_string_where_a_collection_belongs(fake_server, kwargs):
    # A bare string is iterable, so without this check 'draft' would be sent as d, r, a, f, t.
    with pytest.raises(TypeError):
        listmonk.campaigns(**kwargs)
    assert fake_server.requests == []


def test_campaigns_refuses_an_unknown_status(fake_server):
    with pytest.raises(ValueError):
        listmonk.campaigns(statuses=['drafty'])  # ty: ignore[invalid-argument-type]  # deliberate bad status
    assert fake_server.requests == []


@pytest.mark.parametrize('omitted', [{'body': None, 'altbody': None}, {'body': '', 'altbody': ''}, 'missing'])
def test_campaigns_without_body_still_validates(fake_server, omitted):
    raw = campaign_json()
    if omitted == 'missing':
        del raw['body']
        del raw['altbody']
    else:
        raw.update(omitted)
    fake_server.respond('GET', '/api/campaigns', json=page_json([raw]))

    result = listmonk.campaigns(include_body=False)

    assert [c.id for c in result] == [7]
    assert not result[0].body
    assert not result[0].altbody


def test_campaigns_exact_name_match_is_left_to_the_caller(fake_server):
    # query is a server-side search, so near misses come back too; the docstring's recipe filters them out.
    fake_server.respond(
        'GET',
        '/api/campaigns',
        json=page_json([campaign_json(id=1, name='pb509'), campaign_json(id=2, name='pb5090')]),
    )

    found = listmonk.campaigns(query='pb509', include_body=False)
    matches = [c for c in found if c.name == 'pb509']

    assert [c.id for c in found] == [1, 2]
    assert [c.id for c in matches] == [1]


def test_campaign_admin_url_builds_the_admin_link():
    assert listmonk.campaign_admin_url(183) == f'{BASE_URL}/admin/campaigns/183'


def test_campaign_admin_url_needs_only_the_base_url(fake_server):
    listmonk.impl.has_logged_in = False
    listmonk.set_url_base('https://listmonk.example.com/')

    assert listmonk.campaign_admin_url(7) == 'https://listmonk.example.com/admin/campaigns/7'
    assert fake_server.requests == []


def test_campaign_admin_url_requires_the_base_url():
    listmonk.impl.url_base = None
    with pytest.raises(OperationNotAllowedError):
        listmonk.campaign_admin_url(7)


@pytest.mark.parametrize('bad_id', [0, -3, True, False, 7.0, '7', None])
def test_campaign_admin_url_requires_a_positive_int(bad_id):
    with pytest.raises(ValueError):
        listmonk.campaign_admin_url(bad_id)


def test_campaign_by_id_returns_the_campaign(fake_server):
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})

    campaign = listmonk.campaign_by_id(7)

    assert campaign is not None
    assert campaign.subject == 'Our June Update'
    assert campaign.status == 'draft'


def test_campaign_by_id_returns_none_when_missing(fake_server):
    fake_server.respond('GET', '/api/campaigns/123', status_code=400, json={'message': 'Campaign not found.'})
    assert listmonk.campaign_by_id(123) is None


def test_campaign_preview_returns_the_rendered_html(fake_server):
    fake_server.respond('GET', '/api/campaigns/7/preview', text='<h1>Big news</h1>')

    preview = listmonk.campaign_preview_by_id(7)

    assert preview.preview == '<h1>Big news</h1>'


def test_create_campaign_posts_payload_with_defaults(fake_server):
    fake_server.respond('POST', '/api/campaigns', json={'data': campaign_json(id=9, name='Launch Day')})

    campaign = listmonk.create_campaign('Launch Day', 'We are live!', content_type='markdown', body='# Live now')

    assert campaign.id == 9
    payload = fake_server.last_request.json
    assert payload['name'] == 'Launch Day'
    assert payload['subject'] == 'We are live!'
    assert payload['lists'] == [1]  # the default list
    assert payload['content_type'] == 'markdown'
    assert payload['body'] == '# Live now'
    assert payload['media'] == []


def test_create_campaign_serializes_the_scheduled_send_time(fake_server):
    fake_server.respond('POST', '/api/campaigns', json={'data': campaign_json()})
    send_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7)

    listmonk.create_campaign('Scheduled', 'Coming soon', send_at=send_at)

    sent = fake_server.last_request.json['send_at']
    assert isinstance(sent, str)
    assert datetime.datetime.fromisoformat(sent) == send_at


def test_create_campaign_keeps_the_from_address_as_written(fake_server):
    fake_server.respond('POST', '/api/campaigns', json={'data': campaign_json()})

    listmonk.create_campaign('Launch', 'Live', from_email='  Talk Python <News@TalkPython.fm> ')

    assert fake_server.last_request.json['from_email'] == 'Talk Python <News@TalkPython.fm>'


@pytest.mark.parametrize('name, subject', [('', 'Subject'), ('   ', 'Subject'), ('Name', ''), ('Name', '   ')])
def test_create_campaign_requires_name_and_subject(fake_server, name, subject):
    with pytest.raises(ValueError):
        listmonk.create_campaign(name, subject)
    assert fake_server.requests == []


def test_delete_campaign_deletes_an_existing_campaign(fake_server):
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})
    fake_server.respond('DELETE', '/api/campaigns/7', json={'data': True})

    assert listmonk.delete_campaign(7) is True

    assert [(r.method, r.path) for r in fake_server.requests] == [
        ('GET', '/api/campaigns/7'),
        ('DELETE', '/api/campaigns/7'),
    ]


def test_delete_campaign_returns_false_when_missing(fake_server):
    fake_server.respond('GET', '/api/campaigns/123', status_code=400, json={'message': 'Campaign not found.'})

    assert listmonk.delete_campaign(123) is False

    assert [r.method for r in fake_server.requests] == ['GET']


def test_delete_campaign_requires_an_id(fake_server):
    with pytest.raises(ValueError):
        listmonk.delete_campaign(0)


def test_update_campaign_keeps_existing_attachments_by_default(fake_server):
    raw = campaign_json(media=[{'id': 5, 'filename': 'deck.pdf'}], lists=[{'id': 1}, {'id': 2}])
    campaign = models.Campaign(**raw)
    fake_server.respond('PUT', '/api/campaigns/7', json={'data': True})
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})

    updated = listmonk.update_campaign(campaign)

    put = next(r for r in fake_server.requests if r.method == 'PUT')
    assert put.json['media'] == [5]
    assert sorted(put.json['lists']) == [1, 2]
    assert updated is not None
    assert updated.id == 7


def test_update_campaign_can_clear_attachments(fake_server):
    campaign = models.Campaign(**campaign_json(media=[{'id': 5, 'filename': 'deck.pdf'}]))
    fake_server.respond('PUT', '/api/campaigns/7', json={'data': True})
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})

    listmonk.update_campaign(campaign, media_ids=[])

    put = next(r for r in fake_server.requests if r.method == 'PUT')
    assert put.json['media'] == []


def test_update_campaign_drops_a_stale_send_time(fake_server):
    campaign = models.Campaign(**campaign_json(send_at='2020-01-01T00:00:00.000000Z', status='scheduled'))
    fake_server.respond('PUT', '/api/campaigns/7', json={'data': True})
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})

    listmonk.update_campaign(campaign)

    put = next(r for r in fake_server.requests if r.method == 'PUT')
    assert put.json['send_at'] is None


def test_update_campaign_keeps_the_content_type_and_template(fake_server):
    # A markdown campaign on a non-default template must not be reset to richtext or template 1 by an update.
    campaign = models.Campaign(**campaign_json(content_type='markdown', template_id=4))
    campaign.subject = 'A new subject'
    fake_server.respond('PUT', '/api/campaigns/7', json={'data': True})
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json(content_type='markdown', template_id=4)})

    listmonk.update_campaign(campaign)

    put = next(r for r in fake_server.requests if r.method == 'PUT')
    assert put.json['content_type'] == 'markdown'
    assert put.json['template_id'] == 4
    assert put.json['subject'] == 'A new subject'


def test_update_campaign_requires_a_saved_campaign(fake_server):
    with pytest.raises(ValueError):
        listmonk.update_campaign(models.Campaign(**campaign_json(id=0)))


def test_test_campaign_posts_the_campaign_body_with_the_recipients(fake_server):
    stored = campaign_json(
        lists=[{'id': 1}, {'id': 2}],
        altbody='Plain text twin',
        headers=[{'X-Campaign': 'june'}],
        media=[{'id': 5, 'filename': 'deck.pdf'}],
    )
    fake_server.respond('GET', '/api/campaigns/7', json={'data': stored})
    fake_server.respond('POST', '/api/campaigns/7/test', json={'data': True})

    assert listmonk.test_campaign(7, ['pat@example.com', 'sam@example.com']) is True

    assert [(r.method, r.path) for r in fake_server.requests] == [
        ('GET', '/api/campaigns/7'),
        ('POST', '/api/campaigns/7/test'),
    ]
    payload = fake_server.last_request.json
    assert payload['subscribers'] == ['pat@example.com', 'sam@example.com']
    assert payload['lists'] == [1, 2]
    assert payload['subject'] == 'Our June Update'
    assert payload['body'] == '# Big news\n\nHello there!'
    assert payload['template_id'] == 1
    # The test copy must match the real send: altbody and headers travel with it.
    assert payload['altbody'] == 'Plain text twin'
    assert payload['headers'] == [{'X-Campaign': 'june'}]
    # Media IDs stay out: the server keeps stored attachments and would append duplicates.
    assert 'media' not in payload


def test_test_campaign_surfaces_unknown_recipients_as_an_http_error(fake_server):
    # Listmonk only tests to existing subscribers; when none of the addresses are known it
    # answers 400 rather than quietly sending nothing, and the client lets that propagate.
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})
    fake_server.respond(
        'POST', '/api/campaigns/7/test', status_code=400, json={'message': 'No known subscribers to test.'}
    )

    with pytest.raises(httpx2.HTTPStatusError) as excinfo:
        listmonk.test_campaign(7, ['nobody@example.com'])

    assert excinfo.value.response.status_code == 400


def test_test_campaign_returns_false_when_the_campaign_is_missing(fake_server):
    fake_server.respond('GET', '/api/campaigns/123', status_code=400, json={'message': 'Campaign not found.'})

    assert listmonk.test_campaign(123, ['pat@example.com']) is False

    assert [r.method for r in fake_server.requests] == ['GET']


def test_test_campaign_requires_at_least_one_email(fake_server):
    with pytest.raises(ValueError):
        listmonk.test_campaign(7, [])
    assert fake_server.requests == []


def test_test_campaign_requires_an_id(fake_server):
    with pytest.raises(ValueError):
        listmonk.test_campaign(0, ['pat@example.com'])
    assert fake_server.requests == []


def test_set_campaign_status_puts_the_new_status(fake_server):
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})
    fake_server.respond('PUT', '/api/campaigns/7/status', json={'data': campaign_json(status='running')})

    campaign = listmonk.set_campaign_status(7, models.CampaignStatuses.running)

    assert campaign is not None
    assert campaign.status == 'running'
    put = fake_server.last_request
    assert (put.method, put.path) == ('PUT', '/api/campaigns/7/status')
    assert put.json == {'status': 'running'}


def test_set_campaign_status_returns_none_when_the_campaign_is_missing(fake_server):
    fake_server.respond('GET', '/api/campaigns/123', status_code=400, json={'message': 'Campaign not found.'})

    assert listmonk.set_campaign_status(123, models.CampaignStatuses.running) is None

    assert [r.method for r in fake_server.requests] == ['GET']


def test_set_campaign_status_requires_an_id(fake_server):
    with pytest.raises(ValueError):
        listmonk.set_campaign_status(0, models.CampaignStatuses.running)
    assert fake_server.requests == []


def test_set_campaign_status_rejects_an_unknown_status_before_any_request(fake_server):
    with pytest.raises(ValueError):
        listmonk.set_campaign_status(7, 'sending')  # ty: ignore[invalid-argument-type]  # deliberate bad status
    assert fake_server.requests == []


@pytest.mark.parametrize(
    'func, expected_status',
    [
        (listmonk.start_campaign, 'running'),
        (listmonk.pause_campaign, 'paused'),
        (listmonk.cancel_campaign, 'cancelled'),
    ],
)
def test_campaign_status_wrappers_send_their_status(fake_server, func, expected_status):
    fake_server.respond('GET', '/api/campaigns/7', json={'data': campaign_json()})
    fake_server.respond('PUT', '/api/campaigns/7/status', json={'data': campaign_json(status=expected_status)})

    campaign = func(7)

    assert campaign is not None
    assert campaign.status == expected_status
    assert fake_server.last_request.json == {'status': expected_status}
