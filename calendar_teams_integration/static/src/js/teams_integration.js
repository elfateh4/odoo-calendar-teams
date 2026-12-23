odoo.define('calendar_teams_integration.teams_integration', function (require) {
'use strict';

var core = require('web.core');
var Dialog = require('web.Dialog');
var framework = require('web.framework');

var _t = core._t;

/**
 * Teams Integration JavaScript utilities
 */
var TeamsIntegration = {
    
    /**
     * Show Teams integration status notification
     */
    showIntegrationStatus: function(isActive, userName) {
        var message = isActive 
            ? _t('Teams integration is active for ') + userName
            : _t('Teams integration is not configured for ') + userName;
        
        var type = isActive ? 'success' : 'warning';
        
        this.showNotification(message, type);
    },
    
    /**
     * Show notification message
     */
    showNotification: function(message, type) {
        type = type || 'info';
        
        var notification = {
            type: type,
            title: _t('Teams Integration'),
            message: message,
            sticky: false,
        };
        
        if (core.bus) {
            core.bus.trigger('notification', notification);
        }
    },
    
    /**
     * Open Teams meeting in new window
     */
    openTeamsMeeting: function(joinUrl) {
        if (!joinUrl) {
            this.showNotification(_t('No Teams meeting URL available'), 'warning');
            return;
        }
        
        var popup = window.open(
            joinUrl,
            'teams_meeting',
            'width=1200,height=800,scrollbars=yes,resizable=yes'
        );
        
        if (!popup) {
            this.showNotification(
                _t('Popup blocked. Please allow popups and try again.'),
                'warning'
            );
        }
    },
    
    /**
     * Confirm Teams meeting creation
     */
    confirmCreateMeeting: function(eventName, callback) {
        var self = this;
        
        Dialog.confirm(this, 
            _t('Create Teams meeting for "') + eventName + '"?',
            {
                title: _t('Create Teams Meeting'),
                confirm_callback: callback,
            }
        );
    },
    
    /**
     * Show Teams integration setup dialog
     */
    showSetupDialog: function() {
        var self = this;
        
        var dialog = new Dialog(this, {
            title: _t('Teams Integration Setup'),
            size: 'medium',
            $content: $(
                '<div class="teams-setup-dialog">' +
                '<p>' + _t('To enable Teams integration:') + '</p>' +
                '<ol class="teams-setup-steps">' +
                '<li>' + _t('Contact your administrator to configure Microsoft Graph API credentials') + '</li>' +
                '<li>' + _t('Go to your user preferences') + '</li>' +
                '<li>' + _t('Click "Configure Teams Integration"') + '</li>' +
                '<li>' + _t('Authenticate with your Microsoft account') + '</li>' +
                '</ol>' +
                '</div>'
            ),
            buttons: [
                {
                    text: _t('Go to User Preferences'),
                    classes: 'btn-primary',
                    close: true,
                    click: function() {
                        window.location.href = '/web#action=base.action_res_users_my';
                    }
                },
                {
                    text: _t('Cancel'),
                    close: true
                }
            ]
        });
        
        dialog.open();
    },
    
    /**
     * Test Teams integration
     */
    testIntegration: function() {
        var self = this;
        
        framework.blockUI();
        
        $.ajax({
            url: '/calendar_teams/test',
            type: 'GET',
            dataType: 'json',
            success: function(data) {
                framework.unblockUI();
                
                if (data.status === 'success') {
                    self.showNotification(
                        _t('Teams integration test successful: ') + data.message,
                        'success'
                    );
                } else {
                    self.showNotification(
                        _t('Teams integration test failed: ') + data.message,
                        'danger'
                    );
                }
            },
            error: function() {
                framework.unblockUI();
                self.showNotification(
                    _t('Failed to test Teams integration'),
                    'danger'
                );
            }
        });
    }
};

// Export for use in other modules
return TeamsIntegration;

});
