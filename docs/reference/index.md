# API Reference

The full listmonk client API: configuration, list/subscriber/campaign/template management, and transactional email. Every call that makes a request has an awaitable \_async twin, listed right after it.

## Configuration & Authentication

Point the client at your Listmonk instance and authenticate.

[set_url_base()](set_url_base.md#listmonk.set_url_base)  
Set the base URL of your Listmonk instance for all subsequent calls.

[get_base_url()](get_base_url.md#listmonk.get_base_url)  
Return the configured base URL of your Listmonk instance.

[login()](login.md#listmonk.login)  
Log into Listmonk and cache the credentials for the life of your app.

[login_async()](login_async.md#listmonk.login_async)  
Log into Listmonk and cache the credentials for the life of your app.

[verify_login()](verify_login.md#listmonk.verify_login)  
Verify that the stored login credentials are still valid at the server.

[verify_login_async()](verify_login_async.md#listmonk.verify_login_async)  
Verify that the stored login credentials are still valid at the server.

[is_healthy()](is_healthy.md#listmonk.is_healthy)  
Check whether the server is reachable and the stored credentials are valid.

[is_healthy_async()](is_healthy_async.md#listmonk.is_healthy_async)  
Check whether the server is reachable and the stored credentials are valid.

## Mailing Lists

Read and manage mailing lists.

[lists()](lists.md#listmonk.lists)  
Get all mailing lists on the server.

[lists_async()](lists_async.md#listmonk.lists_async)  
Get all mailing lists on the server.

[list_by_id()](list_by_id.md#listmonk.list_by_id)  
Get the full details of a single mailing list by its ID.

[list_by_id_async()](list_by_id_async.md#listmonk.list_by_id_async)  
Get the full details of a single mailing list by its ID.

[create_list()](create_list.md#listmonk.create_list)  
Create a new mailing list on the server.

[create_list_async()](create_list_async.md#listmonk.create_list_async)  
Create a new mailing list on the server.

[update_list()](update_list.md#listmonk.update_list)  
Update an existing mailing list on the server.

[update_list_async()](update_list_async.md#listmonk.update_list_async)  
Update an existing mailing list on the server.

[delete_list()](delete_list.md#listmonk.delete_list)  
Delete a mailing list by its ID.

[delete_list_async()](delete_list_async.md#listmonk.delete_list_async)  
Delete a mailing list by its ID.

## Subscribers

Create, query, update, and manage the status of subscribers.

[subscribers()](subscribers.md#listmonk.subscribers)  
Get the list of subscribers matching the given criteria, or all subscribers if no criteria are given.

[subscribers_async()](subscribers_async.md#listmonk.subscribers_async)  
Get the list of subscribers matching the given criteria, or all subscribers if no criteria are given.

[subscriber_by_email()](subscriber_by_email.md#listmonk.subscriber_by_email)  
Retrieve a single subscriber by their email address (e.g. "some_user@talkpython.fm").

[subscriber_by_email_async()](subscriber_by_email_async.md#listmonk.subscriber_by_email_async)  
Retrieve a single subscriber by their email address (e.g. "some_user@talkpython.fm").

[subscriber_by_id()](subscriber_by_id.md#listmonk.subscriber_by_id)  
Retrieve a single subscriber by their numeric Listmonk ID (e.g. 201).

[subscriber_by_id_async()](subscriber_by_id_async.md#listmonk.subscriber_by_id_async)  
Retrieve a single subscriber by their numeric Listmonk ID (e.g. 201).

[subscriber_by_uuid()](subscriber_by_uuid.md#listmonk.subscriber_by_uuid)  
Retrieve a single subscriber by their UUID (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

[subscriber_by_uuid_async()](subscriber_by_uuid_async.md#listmonk.subscriber_by_uuid_async)  
Retrieve a single subscriber by their UUID (e.g. "c37786af-e6ab-4260-9b49-740a8cd6a7ed").

[create_subscriber()](create_subscriber.md#listmonk.create_subscriber)  
Create a new subscriber on the Listmonk server.

[create_subscriber_async()](create_subscriber_async.md#listmonk.create_subscriber_async)  
Create a new subscriber on the Listmonk server.

[update_subscriber()](update_subscriber.md#listmonk.update_subscriber)  
Update many aspects of a subscriber: email and name, custom attribute data, list membership, and status.

[update_subscriber_async()](update_subscriber_async.md#listmonk.update_subscriber_async)  
Update many aspects of a subscriber: email and name, custom attribute data, list membership, and status.

[add_subscribers_to_lists()](add_subscribers_to_lists.md#listmonk.add_subscribers_to_lists)  
Add a number of subscribers to a number of lists in a single bulk operation.

[add_subscribers_to_lists_async()](add_subscribers_to_lists_async.md#listmonk.add_subscribers_to_lists_async)  
Add a number of subscribers to a number of lists in a single bulk operation.

[enable_subscriber()](enable_subscriber.md#listmonk.enable_subscriber)  
Set a subscriber's global status to enabled.

[enable_subscriber_async()](enable_subscriber_async.md#listmonk.enable_subscriber_async)  
Set a subscriber's global status to enabled.

[disable_subscriber()](disable_subscriber.md#listmonk.disable_subscriber)  
Set a subscriber's status to disabled, pausing their subscription so they will not receive campaigns.

[disable_subscriber_async()](disable_subscriber_async.md#listmonk.disable_subscriber_async)  
Set a subscriber's status to disabled, pausing their subscription so they will not receive campaigns.

[block_subscriber()](block_subscriber.md#listmonk.block_subscriber)  
Add a subscriber to the blocklist, effectively unsubscribing them so they will not receive any mail.

[block_subscriber_async()](block_subscriber_async.md#listmonk.block_subscriber_async)  
Add a subscriber to the blocklist, effectively unsubscribing them so they will not receive any mail.

[unblock_subscriber()](unblock_subscriber.md#listmonk.unblock_subscriber)  
Reverse block_subscriber(): enable the subscriber and confirm their list subscriptions.

[unblock_subscriber_async()](unblock_subscriber_async.md#listmonk.unblock_subscriber_async)  
Reverse block_subscriber_async(): enable the subscriber and confirm their list subscriptions.

[confirm_optin()](confirm_optin.md#listmonk.confirm_optin)  
Confirm a subscriber's opt-in to a list via the API.

[confirm_optin_async()](confirm_optin_async.md#listmonk.confirm_optin_async)  
Confirm a subscriber's opt-in to a list via the API.

[delete_subscriber()](delete_subscriber.md#listmonk.delete_subscriber)  
Completely delete a subscriber from your system (as if they were never there).

[delete_subscriber_async()](delete_subscriber_async.md#listmonk.delete_subscriber_async)  
Completely delete a subscriber from your system (as if they were never there).

## Campaigns

Create, preview, update, test, send, and delete email campaigns.

[campaigns()](campaigns.md#listmonk.campaigns)  
Get the campaigns on the server, optionally filtered on the server side.

[campaigns_async()](campaigns_async.md#listmonk.campaigns_async)  
Get the campaigns on the server, optionally filtered on the server side.

[campaign_by_id()](campaign_by_id.md#listmonk.campaign_by_id)  
Get the full details of a campaign with the given ID.

[campaign_by_id_async()](campaign_by_id_async.md#listmonk.campaign_by_id_async)  
Get the full details of a campaign with the given ID.

[campaign_admin_url()](campaign_admin_url.md#listmonk.campaign_admin_url)  
Build the link to a campaign's page in the Listmonk admin UI.

[campaign_preview_by_id()](campaign_preview_by_id.md#listmonk.campaign_preview_by_id)  
Get the rendered preview of a campaign with the given ID.

[campaign_preview_by_id_async()](campaign_preview_by_id_async.md#listmonk.campaign_preview_by_id_async)  
Get the rendered preview of a campaign with the given ID.

[create_campaign()](create_campaign.md#listmonk.create_campaign)  
Create a new campaign with the given parameters.

[create_campaign_async()](create_campaign_async.md#listmonk.create_campaign_async)  
Create a new campaign with the given parameters.

[update_campaign()](update_campaign.md#listmonk.update_campaign)  
Update an existing campaign with the provided campaign information.

[update_campaign_async()](update_campaign_async.md#listmonk.update_campaign_async)  
Update an existing campaign with the provided campaign information.

[test_campaign()](test_campaign.md#listmonk.test_campaign)  
Send a one-off test copy of a campaign to specific addresses.

[test_campaign_async()](test_campaign_async.md#listmonk.test_campaign_async)  
Send a one-off test copy of a campaign to specific addresses.

[set_campaign_status()](set_campaign_status.md#listmonk.set_campaign_status)  
Move a campaign to a new lifecycle status.

[set_campaign_status_async()](set_campaign_status_async.md#listmonk.set_campaign_status_async)  
Move a campaign to a new lifecycle status.

[start_campaign()](start_campaign.md#listmonk.start_campaign)  
Start sending a campaign.

[start_campaign_async()](start_campaign_async.md#listmonk.start_campaign_async)  
Start sending a campaign.

[pause_campaign()](pause_campaign.md#listmonk.pause_campaign)  
Pause a campaign that is currently sending.

[pause_campaign_async()](pause_campaign_async.md#listmonk.pause_campaign_async)  
Pause a campaign that is currently sending.

[cancel_campaign()](cancel_campaign.md#listmonk.cancel_campaign)  
Stop a campaign for good.

[cancel_campaign_async()](cancel_campaign_async.md#listmonk.cancel_campaign_async)  
Stop a campaign for good.

[delete_campaign()](delete_campaign.md#listmonk.delete_campaign)  
Completely delete a campaign from your system.

[delete_campaign_async()](delete_campaign_async.md#listmonk.delete_campaign_async)  
Completely delete a campaign from your system.

## Media

Upload files to the media library to attach to campaigns.

[upload_media()](upload_media.md#listmonk.upload_media)  
Upload a file to the Listmonk media library.

[upload_media_async()](upload_media_async.md#listmonk.upload_media_async)  
Upload a file to the Listmonk media library.

## Templates

Manage email templates and set the default.

[templates()](templates.md#listmonk.templates)  
Retrieve all templates defined on the Listmonk instance.

[templates_async()](templates_async.md#listmonk.templates_async)  
Retrieve all templates defined on the Listmonk instance.

[template_by_id()](template_by_id.md#listmonk.template_by_id)  
Retrieve a single template by its numeric ID.

[template_by_id_async()](template_by_id_async.md#listmonk.template_by_id_async)  
Retrieve a single template by its numeric ID.

[template_by_name()](template_by_name.md#listmonk.template_by_name)  
Retrieve a single template by its exact name.

[template_by_name_async()](template_by_name_async.md#listmonk.template_by_name_async)  
Retrieve a single template by its exact name.

[template_preview_by_id()](template_preview_by_id.md#listmonk.template_preview_by_id)  
Render and return a preview of a template.

[template_preview_by_id_async()](template_preview_by_id_async.md#listmonk.template_preview_by_id_async)  
Render and return a preview of a template.

[create_template()](create_template.md#listmonk.create_template)  
Create a new template on the Listmonk instance.

[create_template_async()](create_template_async.md#listmonk.create_template_async)  
Create a new template on the Listmonk instance.

[update_template()](update_template.md#listmonk.update_template)  
Update an existing template on the Listmonk instance.

[update_template_async()](update_template_async.md#listmonk.update_template_async)  
Update an existing template on the Listmonk instance.

[set_default_template()](set_default_template.md#listmonk.set_default_template)  
Mark the given template as the default for its type.

[set_default_template_async()](set_default_template_async.md#listmonk.set_default_template_async)  
Mark the given template as the default for its type.

[delete_template()](delete_template.md#listmonk.delete_template)  
Permanently delete a template from the Listmonk instance.

[delete_template_async()](delete_template_async.md#listmonk.delete_template_async)  
Permanently delete a template from the Listmonk instance.

## Transactional Email

Send one-off transactional messages.

[send_transactional_email()](send_transactional_email.md#listmonk.send_transactional_email)  
Send a transactional email through Listmonk to one or more recipients.

[send_transactional_email_async()](send_transactional_email_async.md#listmonk.send_transactional_email_async)  
Send a transactional email through Listmonk to one or more recipients.

## Data Models

Pydantic models returned by and passed to the API functions.

[models.MailingList](models.MailingList.md#listmonk.models.MailingList)  
A mailing list on the Listmonk instance.

[models.SubscriberStatus](models.SubscriberStatus.md#listmonk.models.SubscriberStatus)  
A breakdown of subscriber counts by subscription status for a mailing list.

[models.SubscriberStatuses](models.SubscriberStatuses.md#listmonk.models.SubscriberStatuses)  
The global status of a subscriber on the Listmonk instance.

[models.Subscriber](models.Subscriber.md#listmonk.models.Subscriber)  
A subscriber (contact) on the Listmonk instance.

[models.CreateSubscriberModel](models.CreateSubscriberModel.md#listmonk.models.CreateSubscriberModel)  
The payload used to create a new subscriber.

[models.Campaign](models.Campaign.md#listmonk.models.Campaign)  
An email campaign on the Listmonk instance.

[models.CampaignStatuses](models.CampaignStatuses.md#listmonk.models.CampaignStatuses)  
The lifecycle status of a campaign.

[models.CreateCampaignModel](models.CreateCampaignModel.md#listmonk.models.CreateCampaignModel)  
The payload used to create a new campaign.

[models.UpdateCampaignModel](models.UpdateCampaignModel.md#listmonk.models.UpdateCampaignModel)  
The payload used to update an existing campaign.

[models.CampaignPreview](models.CampaignPreview.md#listmonk.models.CampaignPreview)  
A rendered preview of a campaign.

[models.Template](models.Template.md#listmonk.models.Template)  
An email template on the Listmonk instance.

[models.CreateTemplateModel](models.CreateTemplateModel.md#listmonk.models.CreateTemplateModel)  
The payload used to create a new template.

[models.TemplatePreview](models.TemplatePreview.md#listmonk.models.TemplatePreview)  
A rendered preview of a template.

[models.Media](models.Media.md#listmonk.models.Media)  
A file uploaded to the Listmonk media library.

## Exceptions

Errors raised by the client.

[errors.ValidationError](errors.ValidationError.md#listmonk.errors.ValidationError)  
Raised when an argument fails client-side validation before a request is sent, or when the server returns an empty or malformed JSON response.

[errors.OperationNotAllowedError](errors.OperationNotAllowedError.md#listmonk.errors.OperationNotAllowedError)  
Raised when an operation is not permitted in the client's current state.

[errors.ListmonkFileNotFoundError](errors.ListmonkFileNotFoundError.md#listmonk.errors.ListmonkFileNotFoundError)  
Raised when a local file referenced for upload (e.g. a transactional email attachment) cannot be found.
