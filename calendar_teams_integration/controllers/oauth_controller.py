import json
import logging
import requests
from datetime import datetime, timedelta
from urllib.parse import urlencode

from odoo import http, _
from odoo.http import request
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class TeamsOAuthController(http.Controller):

    @http.route('/calendar_teams/oauth/authorize', type='http', auth='user', methods=['GET'])
    def oauth_authorize(self, **kwargs):
        """Redirect user to Microsoft OAuth2 authorization"""
          # Get OAuth2 configuration
        client_id = request.env['ir.config_parameter'].sudo().get_param('teams_integration.client_id')
        redirect_uri = request.env['ir.config_parameter'].sudo().get_param('teams_integration.redirect_uri')
        scope = request.env['ir.config_parameter'].sudo().get_param('teams_integration.scope')
        tenant_id = request.env['ir.config_parameter'].sudo().get_param('teams_integration.tenant_id')
        
        if not client_id:
            return request.render('calendar_teams_integration.oauth_error', {
                'error': _('Teams integration not configured'),
                'error_description': _('Please contact your administrator to configure Microsoft Teams integration.')
            })
        
        # Use tenant-specific endpoint if tenant_id is configured, otherwise use common
        tenant_endpoint = tenant_id if tenant_id else 'common'
        
        # Build authorization URL
        auth_params = {
            'client_id': client_id,
            'response_type': 'code',
            'redirect_uri': redirect_uri or f"{request.httprequest.host_url}calendar_teams/oauth/callback",
            'scope': scope or 'https://graph.microsoft.com/OnlineMeetings.ReadWrite https://graph.microsoft.com/User.Read',            'response_mode': 'query',            
            'state': str(request.env.user.id)  # Pass user ID for security
        }
        
        auth_url = f"https://login.microsoftonline.com/{tenant_endpoint}/oauth2/v2.0/authorize?{urlencode(auth_params)}"
        
        # Debug logging
        _logger.info(f"OAuth authorize URL: {auth_url}")
        
        # Use JavaScript redirect to bypass nginx proxy_redirect
        return f"""
        <html>
        <head>
            <title>Redirecting to Microsoft...</title>
        </head>
        <body>
            <p>Redirecting to Microsoft for authentication...</p>
            <script>
                window.location.href = "{auth_url}";
            </script>
            <p><a href="{auth_url}">Click here if you are not redirected automatically</a></p>
        </body>
        </html>
        """

    @http.route('/calendar_teams/oauth/callback', type='http', auth='user', methods=['GET'])
    def oauth_callback(self, **kwargs):
        """Handle OAuth2 callback from Microsoft"""
        
        code = kwargs.get('code')
        error = kwargs.get('error')
        state = kwargs.get('state')
        
        if error:
            return request.render('calendar_teams_integration.oauth_error', {
                'error': error,
                'error_description': kwargs.get('error_description', _('Authentication failed'))
            })
        
        if not code:
            return request.render('calendar_teams_integration.oauth_error', {
                'error': _('Missing authorization code'),
                'error_description': _('The authorization process was incomplete.')
            })
        
        # Verify state parameter
        if state != str(request.env.user.id):
            return request.render('calendar_teams_integration.oauth_error', {
                'error': _('Invalid state parameter'),
                'error_description': _('Security validation failed.')
            })
        
        try:
            # Exchange code for tokens
            tokens = self._exchange_code_for_tokens(code)
            
            if tokens:
                # Save tokens to user
                self._save_user_tokens(request.env.user, tokens)
                
                return request.render('calendar_teams_integration.oauth_success', {
                    'user': request.env.user
                })
            else:                return request.render('calendar_teams_integration.oauth_error', {
                    'error': _('Token exchange failed'),
                    'error_description': _('Failed to obtain access tokens from Microsoft.')
                })
                
        except Exception as e:
            _logger.error(f"OAuth callback error: {str(e)}")
            return request.render('calendar_teams_integration.oauth_error', {
                'error': _('Authentication error'),
                'error_description': str(e)
            })

    def _exchange_code_for_tokens(self, code):
        """Exchange authorization code for access tokens"""
        
        # Get OAuth2 configuration
        client_id = request.env['ir.config_parameter'].sudo().get_param('teams_integration.client_id')
        client_secret = request.env['ir.config_parameter'].sudo().get_param('teams_integration.client_secret')
        redirect_uri = request.env['ir.config_parameter'].sudo().get_param('teams_integration.redirect_uri')
        tenant_id = request.env['ir.config_parameter'].sudo().get_param('teams_integration.tenant_id')
        
        if not client_id or not client_secret:
            raise ValidationError(_('Teams integration credentials not configured'))
        
        # Use tenant-specific endpoint if tenant_id is configured, otherwise use common
        tenant_endpoint = tenant_id if tenant_id else 'common'
        
        # Prepare token request
        token_data = {
            'grant_type': 'authorization_code',
            'client_id': client_id,
            'client_secret': client_secret,
            'code': code,
            'redirect_uri': redirect_uri or f"{request.httprequest.host_url}calendar_teams/oauth/callback",
            'scope': 'https://graph.microsoft.com/OnlineMeetings.ReadWrite https://graph.microsoft.com/User.Read'
        }
        
        # Make token request to tenant-specific endpoint
        token_url = f'https://login.microsoftonline.com/{tenant_endpoint}/oauth2/v2.0/token'
        response = requests.post(token_url, data=token_data)
        
        if response.status_code == 200:
            return response.json()
        else:
            _logger.error(f"Token exchange failed: {response.status_code} - {response.text}")
            return None

    def _save_user_tokens(self, user, tokens):
        """Save tokens to user record"""
        
        # Calculate expiration time
        expires_in = tokens.get('expires_in', 3600)
        expires_at = datetime.now() + timedelta(seconds=expires_in)
        
        # Update user with tokens
        user.sudo().write({
            'teams_access_token': tokens.get('access_token'),
            'teams_refresh_token': tokens.get('refresh_token'),
            'teams_token_expires': expires_at
        })
        
        # Get user info from Microsoft Graph
        user._get_teams_user_info()
        
        _logger.info(f"Teams tokens saved successfully for user {user.name}")

    @http.route('/calendar_teams/test', type='http', auth='user', methods=['GET'])
    def test_integration(self, **kwargs):
        """Test Teams integration for current user"""
        
        user = request.env.user
        
        if not user.teams_integration_active:
            return json.dumps({
                'status': 'error',
                'message': 'Teams integration not active'
            })
        
        try:
            # Test API call
            user_info = user._get_teams_user_info()
            
            if user_info:
                return json.dumps({
                    'status': 'success',
                    'message': 'Teams integration working',
                    'user_info': {
                        'name': user_info.get('displayName'),
                        'email': user_info.get('mail'),
                        'id': user_info.get('id')
                    }
                })
            else:
                return json.dumps({
                    'status': 'error',
                    'message': 'Failed to get user info'
                })
                
        except Exception as e:
            return json.dumps({
                'status': 'error',
                'message': str(e)
            })
