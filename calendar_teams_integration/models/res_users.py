from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import requests
import json
import logging
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    teams_access_token = fields.Char(
        string='Teams Access Token',
        help='Microsoft Teams access token for API integration',
        groups='calendar_teams_integration.group_teams_admin'
    )
    
    teams_refresh_token = fields.Char(
        string='Teams Refresh Token',
        help='Microsoft Teams refresh token for renewing access',
        groups='calendar_teams_integration.group_teams_admin'
    )
    
    teams_token_expires = fields.Datetime(
        string='Teams Token Expires',
        help='When the Teams access token expires'
    )
    
    teams_user_id = fields.Char(
        string='Teams User ID',
        help='Microsoft Teams user ID'
    )
    
    teams_integration_active = fields.Boolean(
        string='Teams Integration Active',
        compute='_compute_teams_integration_active',
        help='Whether Teams integration is active for this user'
    )

    @api.depends('teams_access_token', 'teams_token_expires')
    def _compute_teams_integration_active(self):
        """Check if Teams integration is active and token is valid"""
        for user in self:
            try:
                # Use sudo to access restricted fields for computation
                user_sudo = user.sudo()
                if user_sudo.teams_access_token and user_sudo.teams_token_expires:
                    user.teams_integration_active = user_sudo.teams_token_expires > fields.Datetime.now()
                else:
                    user.teams_integration_active = False
            except Exception:
                # If access is denied, assume not active
                user.teams_integration_active = False

    def action_configure_teams_integration(self):
        """Open Teams integration configuration wizard"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Configure Teams Integration'),
            'res_model': 'teams.integration.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_user_id': self.id}
        }

    def action_disconnect_teams(self):
        """Disconnect Teams integration"""
        self.write({
            'teams_access_token': False,
            'teams_refresh_token': False,
            'teams_token_expires': False,
            'teams_user_id': False,
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Teams integration disconnected successfully'),
                'type': 'success',
                'sticky': False,
            }
        }

    def _refresh_teams_token(self):
        """Refresh Microsoft Teams access token"""
        if not self.teams_refresh_token:
            return False
        
        # Get OAuth2 configuration
        client_id = self.env['ir.config_parameter'].sudo().get_param('teams_integration.client_id')
        client_secret = self.env['ir.config_parameter'].sudo().get_param('teams_integration.client_secret')
        
        if not client_id or not client_secret:
            _logger.error("Teams OAuth2 credentials not configured")
            return False
        
        # Prepare token refresh data
        token_data = {
            'grant_type': 'refresh_token',
            'refresh_token': self.teams_refresh_token,
            'client_id': client_id,
            'client_secret': client_secret,
            'scope': 'https://graph.microsoft.com/OnlineMeetings.ReadWrite https://graph.microsoft.com/User.Read'
        }
        
        try:
            response = requests.post(
                'https://login.microsoftonline.com/common/oauth2/v2.0/token',
                data=token_data
            )
            
            if response.status_code == 200:
                token_info = response.json()
                
                # Calculate expiration time
                expires_in = token_info.get('expires_in', 3600)
                expires_at = fields.Datetime.now() + timedelta(seconds=expires_in)
                
                # Update tokens
                self.write({
                    'teams_access_token': token_info.get('access_token'),
                    'teams_refresh_token': token_info.get('refresh_token', self.teams_refresh_token),
                    'teams_token_expires': expires_at
                })
                
                _logger.info(f"Teams token refreshed successfully for user {self.name}")
                return True
            else:
                _logger.error(f"Failed to refresh Teams token: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            _logger.error(f"Error refreshing Teams token: {str(e)}")
            return False

    def _get_teams_user_info(self):
        """Get user information from Microsoft Graph"""
        if not self.teams_access_token:
            return False
        
        headers = {
            'Authorization': f'Bearer {self.teams_access_token}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get('https://graph.microsoft.com/v1.0/me', headers=headers)
            
            if response.status_code == 200:
                user_info = response.json()
                
                # Update Teams user ID
                self.write({
                    'teams_user_id': user_info.get('id')
                })
                
                return user_info
            elif response.status_code == 401:
                # Try to refresh token
                if self._refresh_teams_token():
                    headers['Authorization'] = f'Bearer {self.teams_access_token}'
                    response = requests.get('https://graph.microsoft.com/v1.0/me', headers=headers)
                    if response.status_code == 200:
                        user_info = response.json()
                        self.write({'teams_user_id': user_info.get('id')})
                        return user_info
            
            return False
            
        except Exception as e:
            _logger.error(f"Error getting Teams user info: {str(e)}")
            return False
