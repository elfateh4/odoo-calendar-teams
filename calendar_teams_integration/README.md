# Calendar Teams Integration

## Overview

This Odoo 18 addon automatically creates Microsoft Teams meetings when calendar meetings are created in Odoo. It provides seamless integration between Odoo Calendar and Microsoft Teams using the Microsoft Graph API.

## Features

- **Automatic Teams Meeting Creation**: When you create a calendar event in Odoo, a Teams meeting is automatically created
- **Real-time Synchronization**: Meeting details (title, description, time, participants) are synced with Teams
- **OAuth2 Authentication**: Secure authentication with individual Microsoft accounts
- **Meeting Management**: Update and cancel Teams meetings from Odoo
- **Join URL Integration**: Teams meeting join URLs are embedded in calendar events
- **Multi-user Support**: Each user can connect their own Microsoft account
- **Smart Notifications**: Visual indicators for Teams-enabled meetings

## Requirements

- Odoo 18
- Microsoft 365 account with Teams access
- Microsoft Azure App Registration
- Internet connection for API calls

## Installation

1. Copy the `calendar_teams_integration` folder to your Odoo addons directory
2. Restart the Odoo server
3. Go to Apps and install "Calendar Teams Integration"

## Configuration

### 1. Microsoft Azure Setup

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to "Azure Active Directory" > "App registrations"
3. Click "New registration"
4. Configure:
   - **Name**: "Odoo Teams Integration"
   - **Redirect URI**: `https://your-odoo-domain.com/calendar_teams/oauth/callback`
5. Note the **Application (client) ID**
6. Go to "Certificates & secrets" and create a new client secret
7. Note the **Client secret value**
8. Go to "API permissions" and add:
   - Microsoft Graph > Delegated permissions > OnlineMeetings.ReadWrite
   - Microsoft Graph > Delegated permissions > User.Read
9. Grant admin consent for the permissions

### 2. Odoo Configuration

1. Go to **Settings** > **Teams Integration** > **OAuth2 Configuration**
2. Enter your **Client ID** and **Client Secret** from Azure
3. Save the configuration

### 3. User Setup

Each user who wants Teams integration must:

1. Go to **Settings** > **Users & Companies** > **Users**
2. Edit their user record
3. Go to the **Teams Integration** tab
4. Click **Configure Teams Integration**
5. Authenticate with their Microsoft account
6. Grant the required permissions

## Usage

### Automatic Meeting Creation

1. Create a new calendar event in Odoo
2. Ensure "Auto Create Teams Meeting" is checked (default)
3. Save the event
4. A Teams meeting will be automatically created
5. The Teams join URL will be added to the event description

### Manual Meeting Creation

1. Create a calendar event with "Auto Create Teams Meeting" unchecked
2. Open the event
3. Click "Create Teams Meeting" button
4. The Teams meeting will be created and linked

### Managing Teams Meetings

- **View Meetings**: Go to **Teams Integration** > **Teams Meetings**
- **Join Meeting**: Click the "Join Teams Meeting" button
- **Cancel Meeting**: Use the "Cancel Meeting" button
- **Update Meeting**: Edit the calendar event to update the Teams meeting

## Security

- All tokens are stored encrypted in the database
- OAuth2 flow ensures secure authentication
- Each user controls their own Microsoft account connection
- Tokens are automatically refreshed before expiration

## Troubleshooting

### Common Issues

1. **"Teams integration not configured" error**
   - Check that Client ID and Client Secret are set in system parameters
   - Verify Azure app registration settings

2. **Authentication fails**
   - Ensure redirect URI matches exactly (including https/http)
   - Check that API permissions are granted in Azure

3. **Meetings not created automatically**
   - Verify user has active Teams integration
   - Check that user is the organizer of the meeting
   - Review server logs for API errors

### Debug Mode

System administrators can enable debug mode to view token information:

1. Enable developer mode
2. Go to user settings
3. Teams Integration tab will show debug information

## API Endpoints

- `/calendar_teams/oauth/authorize` - Start OAuth2 flow
- `/calendar_teams/oauth/callback` - Handle OAuth2 callback
- `/calendar_teams/test` - Test integration status

## Limitations

- Only the meeting organizer's Teams account is used
- Requires internet connection for API calls
- Subject to Microsoft Graph API rate limits
- Teams meeting features depend on Microsoft 365 subscription level

## Support

For support, please check:
1. Server logs for error messages
2. Microsoft Graph API documentation
3. Azure app registration settings
4. Network connectivity to Microsoft services

## License

This addon is licensed under LGPL-3.
