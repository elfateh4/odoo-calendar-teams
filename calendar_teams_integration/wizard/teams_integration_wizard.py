from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class TeamsIntegrationWizard(models.TransientModel):
    _name = 'teams.integration.wizard'
    _description = 'Teams Integration Configuration Wizard'

    user_id = fields.Many2one(
        'res.users',
        string='User',
        required=True,
        default=lambda self: self.env.user
    )
    
    state = fields.Selection([
        ('info', 'Information'),
        ('authorize', 'Authorization')
    ], string='State', default='info')

    def action_start_authorization(self):
        """Start the OAuth2 authorization process"""
        
        # Check if Teams integration is configured
        client_id = self.env['ir.config_parameter'].sudo().get_param('teams_integration.client_id')
        
        if not client_id:
            raise ValidationError(_(
                'Teams integration is not configured. '
                'Please contact your administrator to set up the Microsoft Graph API credentials.'
            ))
        
        # Return action to redirect to OAuth URL
        return {
            'type': 'ir.actions.act_url',
            'url': '/calendar_teams/oauth/authorize',
            'target': 'new',
        }

    def action_test_integration(self):
        """Test the current Teams integration"""
        
        user = self.user_id
        
        if not user.teams_integration_active:
            raise ValidationError(_('Teams integration is not active for this user.'))
        
        try:
            user_info = user._get_teams_user_info()
            
            if user_info:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': _('Teams integration is working correctly! Connected as: %s') % user_info.get('displayName', 'Unknown'),
                        'type': 'success',
                        'sticky': False,
                    }
                }
            else:
                raise ValidationError(_('Failed to connect to Microsoft Teams. Please reconfigure the integration.'))
                
        except Exception as e:
            raise ValidationError(_('Teams integration test failed: %s') % str(e))
