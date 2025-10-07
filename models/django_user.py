from odoo import models, fields, api
import requests
import logging
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import requests
import logging
import re
_logger = logging.getLogger(__name__)


class DjangoUser(models.Model):
    _name = 'django.user'
    _description = 'Django User'
    _rec_name = 'username'

    unique_token = fields.Char(string='Token', required=True)
    username = fields.Char(string='Username', required=True)
    email = fields.Char(string='Email', required=True)
    storename = fields.Char(string='Store Name', required=True)
    django_id = fields.Integer(string='Django ID', readonly=True)
    sync_date = fields.Datetime(string='Sync Date', readonly=True)

    @api.constrains('email')
    def _check_valid_email(self):
        """Validate email format"""
        for record in self:
            if record.email:
                # Simple email validation regex
                email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_regex, record.email):
                    raise ValidationError(
                        _('Please enter a valid email address'))

    @api.model
    def fetch_users_from_django(self, token):
        """Fetch users from Django API"""
        try:
            url = f"http://127.0.0.1:8000/api/users/{token}/"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                return response.json()
            else:
                _logger.error(
                    f"Django API Error: {response.status_code} - {response.text}")
                return None

        except requests.exceptions.RequestException as e:
            _logger.error(f"Request failed: {e}")
            return None
        except Exception as e:
            _logger.error(f"Unexpected error: {e}")
            return None

    def action_sync_users(self, token):
        """Sync users from Django API"""
        users_data = self.fetch_users_from_django(token)

        if not users_data:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Error',
                    'message': 'Failed to fetch users from Django API',
                    'type': 'danger',
                    'sticky': False,
                }
            }

        # Create or update users
        for user_data in users_data:
            user = self.search(
                [('username', '=', user_data.get('username'))], limit=1)

            vals = {
                'unique_token': token,
                'username': user_data.get('username'),
                'email': user_data.get('email'),
                'storename': user_data.get('storename'),
                'django_id': user_data.get('id'),
                'sync_date': fields.Datetime.now(),
            }

            if user:
                user.write(vals)
            else:
                self.create(vals)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Success',
                'message': f'Synced {len(users_data)} users successfully',
                'type': 'success',
                'sticky': False,
            }
        }
