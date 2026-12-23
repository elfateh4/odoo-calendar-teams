# Odoo 18 · Microsoft Teams Calendar Integration

An Odoo 18 addon that turns Odoo calendar events into real Microsoft Teams meetings, through the Microsoft Graph API and a per-user OAuth2 flow.

![Odoo 18](https://img.shields.io/badge/Odoo-18.0-875A7B)
![License](https://img.shields.io/badge/license-LGPL--3-blue)

## What it does

- Creates a Teams meeting automatically whenever a user saves a calendar event.
- Writes the Teams join URL onto the event so the link is in the invitation.
- Syncs the subject, description, start, end and participants with Teams.
- Updates the meeting when the event changes, and cancels it when the event is deleted.
- Stores each user's Microsoft tokens separately, so every user connects their own account.
- Refreshes expired tokens on its own.
- Adds a Teams Integration menu for the meetings list and the OAuth2 configuration.

## How it works

1. An administrator registers an application in Azure and puts the client ID, client secret and tenant ID into Odoo's system parameters.
2. Each user opens their user record, goes to the Teams Integration tab and authorises the app once.
3. Odoo keeps the access and refresh tokens per user.
4. On create, write and unlink of `calendar.event`, the module calls Microsoft Graph (`/me/onlineMeetings`) with that user's token and stores the result on the event.

The Graph calls live in `models/calendar_event.py`, the token handling in `models/res_users.py`, and the OAuth2 redirect in `controllers/oauth_controller.py`.

## Requirements

- Odoo 18.0
- Python `requests` (already present in the official Odoo image)
- A Microsoft 365 account with Teams
- An Azure app registration (free)

## Quick start

The repo ships a compose file that runs Odoo 18 with PostgreSQL and mounts this folder as an addons directory.

```bash
make up          # start Odoo and PostgreSQL
make logs        # follow the Odoo log
```

Open http://localhost:8069, create a database, then install **Calendar Teams Integration** from the Apps list (turn on developer mode if it is hidden).

Command line equivalent:

```bash
make install     # odoo -d odoo -i calendar_teams_integration --stop-after-init
```

## Configuration

### 1. Azure app registration

1. Azure Portal → Microsoft Entra ID → App registrations → New registration.
2. Name it anything, choose the account types your organisation needs.
3. Redirect URI, type Web: `https://your-odoo-domain.com/calendar_teams/oauth/callback`
4. Certificates & secrets → New client secret, copy the value.
5. API permissions → Microsoft Graph → Delegated: `OnlineMeetings.ReadWrite` and `User.Read`, then grant admin consent.
6. Copy the Application (client) ID and the Directory (tenant) ID.

### 2. Odoo settings

Settings → Teams Integration → OAuth2 Configuration, and fill in:

| Field | System parameter |
|---|---|
| Client ID | `teams_integration.client_id` |
| Client secret | `teams_integration.client_secret` |
| Tenant ID | `teams_integration.tenant_id` |
| Redirect URI | `teams_integration.redirect_uri` |

The parameters are created empty by the module, so nothing is committed to the repository.

### 3. Per user

Settings → Users → open a user → Teams Integration tab → Configure Teams Integration → sign in with Microsoft.

## Usage

- **Automatic**: create a calendar event with *Auto Create Teams Meeting* ticked (the default) and save. The join URL appears on the event.
- **Manual**: untick the option, save, then use *Create Teams Meeting* on the event.
- **Manage**: Teams Integration → Teams Meetings lists every meeting with Join, Update and Cancel actions.

## Endpoints

| Route | Purpose |
|---|---|
| `/calendar_teams/oauth/authorize` | Starts the OAuth2 flow |
| `/calendar_teams/oauth/callback` | Handles the redirect from Microsoft |
| `/calendar_teams/test` | Reports integration status for the current user |

## Security

- Client credentials are configuration, never code.
- Tokens are stored per user and refreshed before they expire.
- A user can only create meetings with their own Microsoft account.
- Access to the Teams menu is limited to the `group_teams_manager` group.
- Tokens are stored in the database on the user record and are not encrypted at rest; protect them with database access control and encrypted backups.

## Limitations

- The meeting is created with the organiser's Microsoft account.
- Needs outbound internet access to `login.microsoftonline.com` and `graph.microsoft.com`.
- Subject to Microsoft Graph rate limits.
- Some meeting options depend on the Microsoft 365 plan.

## Screenshots

Drop screenshots into `docs/screenshots/` and link them here (calendar event with the Teams tab, the OAuth2 settings page, the meetings list).

## Compatibility

Odoo 18.0 (Community and Enterprise). Tested on PostgreSQL 16.

## License

LGPL-3. See [LICENSE](LICENSE).
