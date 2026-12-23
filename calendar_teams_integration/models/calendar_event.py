from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import requests
import json
import logging
from datetime import datetime

_logger = logging.getLogger(__name__)


class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    teams_meeting_id = fields.Char(
        string='Teams Meeting ID',
        readonly=True,
        help='Microsoft Teams meeting ID'
    )
    
    teams_join_url = fields.Char(
        string='Teams Join URL',
        readonly=True,
        help='Microsoft Teams meeting join URL'
    )
    
    teams_meeting_created = fields.Boolean(
        string='Teams Meeting Created',
        default=False,
        readonly=True,
        help='Whether Teams meeting has been created'
    )
    
    auto_create_teams_meeting = fields.Boolean(
        string='Auto Create Teams Meeting',
        default=True,
        help='Automatically create Microsoft Teams meeting for this event'
    )
    
    organizer_teams_connected = fields.Boolean(
        string='Organizer Teams Connected',
        compute='_compute_organizer_teams_connected',
        help='Whether the event organizer has Teams integration configured'
    )
    
    @api.depends('user_id', 'user_id.teams_integration_active')
    def _compute_organizer_teams_connected(self):
        """Compute whether the event organizer has Teams integration active"""
        for event in self:
            try:
                organizer = event.user_id or self.env.user
                # Use sudo to safely check teams integration status
                organizer_sudo = organizer.sudo()
                event.organizer_teams_connected = organizer_sudo.teams_integration_active
            except Exception:
                # If access is denied, assume not connected
                event.organizer_teams_connected = False

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to automatically create Teams meetings"""
        _logger.info(f"Creating {len(vals_list)} calendar events")
        events = super().create(vals_list)
        
        for event in events:
            _logger.info(f"Processing event {event.id}: auto_create={event.auto_create_teams_meeting}, already_created={event.teams_meeting_created}")
            if event.auto_create_teams_meeting and not event.teams_meeting_created:
                try:
                    _logger.info(f"Attempting to create Teams meeting for event {event.id}")
                    success = self._create_teams_meeting(event)
                    _logger.info(f"Teams meeting creation result for event {event.id}: {success}")
                except Exception as e:
                    _logger.error(f"Failed to create Teams meeting for event {event.id}: {str(e)}")
        
        return events

    def write(self, vals):
        """Override write to update Teams meetings when event changes"""
        result = super().write(vals)
        
        # Update Teams meeting if event details changed
        update_fields = ['name', 'description', 'start', 'stop', 'partner_ids']
        if any(field in vals for field in update_fields):
            for event in self:
                if event.teams_meeting_created and event.teams_meeting_id:
                    try:
                        self._update_teams_meeting(event)
                    except Exception as e:
                        _logger.warning(f"Failed to update Teams meeting for event {event.id}: {str(e)}")
        
        return result

    def unlink(self):
        """Override unlink to cancel Teams meetings when event is deleted"""
        for event in self:
            if event.teams_meeting_created and event.teams_meeting_id:
                try:
                    self._cancel_teams_meeting(event)
                except Exception as e:
                    _logger.warning(f"Failed to cancel Teams meeting for event {event.id}: {str(e)}")
        
        return super().unlink()

    def _create_teams_meeting(self, event):
        """Create Microsoft Teams meeting for the calendar event"""
        organizer = event.user_id or self.env.user
        _logger.info(f"Creating Teams meeting for event {event.id}, organizer: {organizer.name}")
        
        # Check if organizer has Teams integration configured
        if not organizer.teams_access_token:
            _logger.warning(f"User {organizer.name} doesn't have Teams access token configured")
            return False
        
        _logger.info(f"User {organizer.name} has Teams access token, proceeding with meeting creation")
        
        # Prepare meeting data
        meeting_data = self._prepare_teams_meeting_data(event)
        _logger.info(f"Meeting data prepared: {meeting_data}")
          # Create Teams meeting via Graph API        
        teams_meeting = self._call_teams_api(
            organizer,
            'POST',
            '/me/calendar/events',
            meeting_data
        )
        
        _logger.info(f"Teams API response: {teams_meeting}")
        
        if teams_meeting:
            # Extract Teams meeting information from response
            meeting_id = teams_meeting.get('id')
            online_meeting = teams_meeting.get('onlineMeeting', {})
            join_url = online_meeting.get('joinUrl')
            conference_id = online_meeting.get('conferenceId')
            
            # Log the response structure for debugging
            _logger.info(f"Teams meeting response - ID: {meeting_id}, joinUrl: {join_url}, conferenceId: {conference_id}")
            
            if not join_url:
                _logger.warning(f"No join URL found in Teams meeting response for event {event.id}")
                _logger.debug(f"Full response: {teams_meeting}")
                return False
            
            # Update the calendar event with Teams meeting information
            event.write({
                'teams_meeting_id': meeting_id,
                'teams_join_url': join_url,
                'teams_meeting_created': True
            })
            
            # Update event description to include Teams link (only if not already present)
            description = event.description or ''
            teams_link = f"\n\nJoin Microsoft Teams Meeting: {join_url}"
            if join_url not in description:
                event.write({
                    'description': description + teams_link
                })
            
            _logger.info(f"Teams meeting created successfully for event {event.id} with join URL: {join_url}")
            return True
        else:
            _logger.error(f"Failed to create Teams meeting for event {event.id} - no response received")
            return False

    def _update_teams_meeting(self, event):
        """Update existing Teams meeting"""
        organizer = event.user_id or self.env.user
        
        if not organizer.teams_access_token or not event.teams_meeting_id:
            return False
        
        # Prepare updated meeting data
        meeting_data = self._prepare_teams_meeting_data(event)
          # Update Teams meeting via Graph API
        updated_meeting = self._call_teams_api(
            organizer,
            'PATCH',
            f'/me/calendar/events/{event.teams_meeting_id}',
            meeting_data
        )
        
        if updated_meeting:
            _logger.info(f"Teams meeting updated successfully for event {event.id}")
            return True
        
        return False

    def _cancel_teams_meeting(self, event):
        """Cancel Teams meeting"""
        organizer = event.user_id or self.env.user
        
        if not organizer.teams_access_token or not event.teams_meeting_id:
            return False
        
        # Cancel Teams meeting via Graph API
        result = self._call_teams_api(
            organizer,
            'DELETE',
            f'/me/calendar/events/{event.teams_meeting_id}'
        )
        
        if result is not False:
            _logger.info(f"Teams meeting cancelled successfully for event {event.id}")
            return True
        
        return False

    def _prepare_teams_meeting_data(self, event):
        """Prepare meeting data for Teams API"""
        # Convert Odoo datetime to ISO format with timezone
        start_time = event.start.isoformat()
        end_time = event.stop.isoformat()
        
        # Use calendar events API with Teams meeting provider
        meeting_data = {
            'subject': event.name or 'Odoo Meeting',
            'start': {
                'dateTime': start_time,
                'timeZone': 'UTC'
            },
            'end': {
                'dateTime': end_time,
                'timeZone': 'UTC'
            },
            'isOnlineMeeting': True,
            'onlineMeetingProvider': 'teamsForBusiness'
        }
        
        # Add location if present
        if event.location:
            meeting_data['location'] = {
                'displayName': event.location
            }
        
        # Add attendees if present
        if event.partner_ids:
            attendees = []
            for partner in event.partner_ids:
                if partner.email:
                    attendees.append({
                        'emailAddress': {
                            'address': partner.email,
                            'name': partner.name or partner.email
                        },
                        'type': 'required'
                    })
            
            if attendees:
                meeting_data['attendees'] = attendees
                _logger.info(f"Added {len(attendees)} attendees to Teams meeting")
        
        # Add description if present
        if event.description:
            # Strip out any existing Teams links to avoid duplication
            clean_description = event.description
            if "Join Microsoft Teams Meeting:" in clean_description:
                lines = clean_description.split('\n')
                clean_lines = [line for line in lines if not line.strip().startswith('Join Microsoft Teams Meeting:')]
                clean_description = '\n'.join(clean_lines).strip()
            
            if clean_description:
                meeting_data['body'] = {
                    'contentType': 'text',
                    'content': clean_description
                }
        
        return meeting_data

    def _call_teams_api(self, user, method, endpoint, data=None):
        """Make API call to Microsoft Graph"""
        if not user.teams_access_token:
            return False
        
        url = f'https://graph.microsoft.com/v1.0{endpoint}'
        
        headers = {
            'Authorization': f'Bearer {user.teams_access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=data)
            elif method == 'PATCH':
                response = requests.patch(url, headers=headers, json=data)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            else:
                return False
            
            if response.status_code == 401:
                # Token expired, try to refresh
                if user._refresh_teams_token():
                    headers['Authorization'] = f'Bearer {user.teams_access_token}'
                    # Retry the request
                    if method == 'GET':
                        response = requests.get(url, headers=headers)
                    elif method == 'POST':
                        response = requests.post(url, headers=headers, json=data)
                    elif method == 'PATCH':
                        response = requests.patch(url, headers=headers, json=data)
                    elif method == 'DELETE':
                        response = requests.delete(url, headers=headers)
            
            if response.status_code in [200, 201, 204]:
                return response.json() if response.content else True
            else:
                _logger.error(f"Teams API error: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            _logger.error(f"Error calling Teams API: {str(e)}")
            return False

    def action_create_teams_meeting(self):
        """Manual action to create Teams meeting"""
        for event in self:
            if not event.teams_meeting_created:
                try:
                    self._create_teams_meeting(event)
                    if event.teams_meeting_created:
                        return {
                            'type': 'ir.actions.client',
                            'tag': 'display_notification',
                            'params': {
                                'message': _('Teams meeting created successfully!'),
                                'type': 'success',
                                'sticky': False,
                            }
                        }
                except Exception as e:
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'message': _('Failed to create Teams meeting: %s') % str(e),
                            'type': 'danger',
                            'sticky': True,
                        }
                    }

    def action_open_teams_meeting(self):
        """Action to open Teams meeting in browser"""
        for event in self:
            if event.teams_join_url:
                return {
                    'type': 'ir.actions.act_url',
                    'url': event.teams_join_url,
                    'target': 'new',
                }
            else:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': _('No Teams meeting URL available for this event.'),
                        'type': 'warning',
                        'sticky': False,
                    }
                }
    
    def action_diagnose_teams_integration(self):
        """Diagnostic action to check Teams integration status"""
        for event in self:
            organizer = event.user_id or self.env.user
            
            diagnostics = []
            diagnostics.append(f"Event ID: {event.id}")
            diagnostics.append(f"Event Name: {event.name}")
            diagnostics.append(f"Organizer: {organizer.name}")
            diagnostics.append(f"Auto Create Teams Meeting: {event.auto_create_teams_meeting}")
            diagnostics.append(f"Teams Meeting Created: {event.teams_meeting_created}")
            diagnostics.append(f"Teams Meeting ID: {event.teams_meeting_id}")
            diagnostics.append(f"Teams Join URL: {event.teams_join_url}")
            
            # Check organizer's Teams integration
            diagnostics.append(f"Organizer has access token: {bool(organizer.teams_access_token)}")
            diagnostics.append(f"Teams integration active: {organizer.teams_integration_active}")
            
            if organizer.teams_token_expires:
                diagnostics.append(f"Token expires: {organizer.teams_token_expires}")
            else:
                diagnostics.append("Token expires: No expiration date set")
            
            # Check system configuration
            client_id = self.env['ir.config_parameter'].sudo().get_param('teams_integration.client_id')
            diagnostics.append(f"System has client_id configured: {bool(client_id)}")
            
            message = "\n".join(diagnostics)
            _logger.info(f"Teams Integration Diagnostics:\n{message}")
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Teams Integration Diagnostics',
                    'message': message.replace('\n', '<br/>'),
                    'type': 'info',
                    'sticky': True,
                }
            }

    def action_configure_teams_integration(self):
        """Action to configure Teams integration for the event organizer"""
        for event in self:
            organizer = event.user_id or self.env.user
            return organizer.action_configure_teams_integration()
