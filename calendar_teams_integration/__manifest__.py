{
    'name': 'Calendar Teams Integration',
    'version': '18.0.1.0.0',
    'category': 'Productivity/Calendar',
    'summary': 'Automatically create Microsoft Teams meetings when calendar meetings are created',
    'description': """
Calendar Teams Integration
==========================

This module provides automatic integration between Odoo Calendar and Microsoft Teams:

Features:
---------
* Automatically creates Teams meetings when calendar meetings are created
* Syncs meeting data (title, description, date, time, participants) with Teams
* Links each user's Teams account using Microsoft Graph API
* Provides Teams meeting join URL in calendar events
* Supports meeting updates and cancellations
* OAuth2 authentication with Microsoft Graph API
* Secure token management for Teams integration

Requirements:
-------------
* Microsoft 365 account with Teams access
* Microsoft Graph API application registration
* OAuth2 credentials configured in Odoo settings

Configuration:
--------------
1. Register your application in Microsoft Azure App Registration
2. Configure OAuth2 credentials in Odoo System Parameters
3. Users authenticate with their Microsoft accounts
4. Teams meetings are automatically created for calendar events
    """,
    'author': 'Mohamed Elfateh',
    'depends': ['base', 'calendar', 'mail'],
    'external_dependencies': {
        'python': ['requests'],
    },
    'data': [
        'security/teams_security.xml',
        'security/ir.model.access.csv',
        'data/system_parameters.xml',
        'wizard/teams_integration_wizard_views.xml',
        'views/calendar_event_views.xml',
        'views/res_users_views.xml',
        'views/teams_config_views.xml',
        'views/menu.xml',
        'templates/oauth_templates.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'calendar_teams_integration/static/src/js/teams_integration.js',
            'calendar_teams_integration/static/src/css/teams_integration.css',
        ],
    },
    'license': 'LGPL-3',
    'application': False,
    'installable': True,
    'auto_install': False,
}
