from odoo import models, fields, api, _
import logging

_logger = logging.getLogger(__name__)


class TeamsMeeting(models.Model):
    _name = 'teams.meeting'
    _description = 'Microsoft Teams Meeting'
    _order = 'create_date desc'

    name = fields.Char(
        string='Meeting Name',
        required=True,
        help='Name of the Teams meeting'
    )
    
    teams_meeting_id = fields.Char(
        string='Teams Meeting ID',
        required=True,
        help='Microsoft Teams meeting ID'
    )
    
    calendar_event_id = fields.Many2one(
        'calendar.event',
        string='Calendar Event',
        help='Related calendar event'
    )
    
    organizer_id = fields.Many2one(
        'res.users',
        string='Organizer',
        required=True,
        help='Meeting organizer'
    )
    
    join_url = fields.Char(
        string='Join URL',
        help='Microsoft Teams meeting join URL'
    )
    
    start_datetime = fields.Datetime(
        string='Start Date/Time',
        required=True,
        help='Meeting start date and time'
    )
    
    end_datetime = fields.Datetime(
        string='End Date/Time',
        required=True,
        help='Meeting end date and time'
    )
    
    description = fields.Text(
        string='Description',
        help='Meeting description'
    )
    
    attendee_emails = fields.Text(
        string='Attendee Emails',
        help='Comma-separated list of attendee email addresses'
    )
    
    status = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='scheduled', help='Meeting status')
    
    active = fields.Boolean(
        string='Active',
        default=True,
        help='Whether the meeting is active'
    )

    def name_get(self):
        """Custom name display"""
        result = []
        for meeting in self:
            name = f"{meeting.name} ({meeting.start_datetime.strftime('%Y-%m-%d %H:%M')})"
            result.append((meeting.id, name))
        return result

    def action_open_teams_meeting(self):
        """Open Teams meeting in browser"""
        if self.join_url:
            return {
                'type': 'ir.actions.act_url',
                'url': self.join_url,
                'target': 'new',
            }
        else:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': _('No Teams meeting URL available'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

    def action_cancel_meeting(self):
        """Cancel Teams meeting"""
        for meeting in self:
            if meeting.calendar_event_id:
                try:
                    # Cancel through calendar event
                    meeting.calendar_event_id._cancel_teams_meeting(meeting.calendar_event_id)
                    meeting.write({'status': 'cancelled', 'active': False})
                except Exception as e:
                    _logger.error(f"Failed to cancel Teams meeting {meeting.id}: {str(e)}")
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'message': _('Failed to cancel meeting: %s') % str(e),
                            'type': 'danger',
                            'sticky': True,
                        }
                    }
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Meeting cancelled successfully'),
                'type': 'success',
                'sticky': False,
            }
        }
