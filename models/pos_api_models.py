

# ######################### Working##########################################


# from odoo import models, fields, api, _
# from odoo.exceptions import UserError
# import requests
# import json
# import logging

# _logger = logging.getLogger(__name__)


# class DjangoTokenSearch(models.TransientModel):
#     _name = 'django.token.search'
#     _description = 'Django Token Search Form'

#     token = fields.Char('Token', required=True,
#                         help='Enter the token to search for users')
#     api_url = fields.Char(
#         'API URL', default='http://127.0.0.1:8000/api/users/', help='Django API base URL')

#     def search_users_by_token(self):
#         """Search users by token from Django API"""
#         if not self.token:
#             raise UserError(_('Please enter a token'))

#         # FIRST: Mark that token search has been used and store the last token
#         self._mark_token_search_used(self.token)

#         try:
#             # Construct the full API URL
#             full_url = f"{self.api_url}{self.token}/"

#             # Make API request
#             response = requests.get(full_url, timeout=10)

#             if response.status_code == 200:
#                 users_data = response.json()

#                 # Create or update Django users in Odoo
#                 created_users = self._create_django_users(
#                     users_data, self.token)

#                 if created_users:
#                     # Close the wizard and redirect to Django Users list filtered by this token
#                     return {
#                         'type': 'ir.actions.act_window',
#                         'name': f'Orders - Token: {self.token}',
#                         'res_model': 'django.user',
#                         'view_mode': 'list,form',
#                         'domain': [('token', '=', self.token)],
#                         'context': {
#                             'search_default_token_filter': self.token,
#                             'default_token': self.token,
#                         },
#                         'target': 'current',
#                     }
#                 else:
#                     return {
#                         'type': 'ir.actions.client',
#                         'tag': 'display_notification',
#                         'params': {
#                             'title': _('Info'),
#                             'message': _('No users found for token: %s') % self.token,
#                             'type': 'info',
#                             'sticky': False,
#                         }
#                     }
#             elif response.status_code == 404:
#                 raise UserError(_('No users found for this token'))
#             else:
#                 raise UserError(_('API Error: %s') % response.text)

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to Django API: %s') % str(e))

#     def _create_django_users(self, users_data, token):
#         """Create or update Django users in Odoo"""
#         django_user_obj = self.env['django.user']

#         # Clear existing users for this token to avoid duplicates
#         existing_users = django_user_obj.search([('token', '=', token)])
#         existing_users.unlink()

#         # Create new users
#         created_users = []
#         for user_data in users_data:
#             user = django_user_obj.create({
#                 'token': token,
#                 'username': user_data.get('username', ''),
#                 'email': user_data.get('email', ''),
#                 'storename': user_data.get('storename', ''),
#                 'django_user_id': user_data.get('id', 0),
#             })
#             created_users.append(user)

#         return created_users

#     def _mark_token_search_used(self, token):
#         """Mark that token search has been used and store the last token as active"""
#         # Create a permanent record to track that token search was used
#         settings_obj = self.env['django.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'token_search_used': True,
#                 'last_used_token': token,
#                 'token_active': True
#             })
#         else:
#             settings_obj.create({
#                 'name': 'Django Integration Settings',
#                 'token_search_used': True,
#                 'last_used_token': token,
#                 'token_active': True
#             })

#         # Also set system parameters as backup
#         self.env['ir.config_parameter'].sudo().set_param(
#             'django_user_integration.token_search_used', 'True'
#         )
#         self.env['ir.config_parameter'].sudo().set_param(
#             'django_user_integration.last_used_token', token
#         )
#         self.env['ir.config_parameter'].sudo().set_param(
#             'django_user_integration.token_active', 'True'
#         )


# class DjangoTokenSettings(models.TransientModel):
#     _name = 'django.token.settings'
#     _description = 'Django Token Settings Form'

#     current_token = fields.Char('Current Token', readonly=True)
#     new_token = fields.Char(
#         'New Token', help='Enter new token to replace current one')
#     token_status = fields.Selection([
#         ('active', 'Active'),
#         ('inactive', 'Inactive')
#     ], string='Token Status', readonly=True)
#     api_url = fields.Char(
#         'API URL', default='http://127.0.0.1:8000/api/users/', help='Django API base URL')

#     @api.model
#     def default_get(self, fields):
#         """Load current token settings"""
#         res = super(DjangoTokenSettings, self).default_get(fields)

#         settings_obj = self.env['django.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if setting:
#             res['current_token'] = setting.last_used_token or ''
#             res['token_status'] = 'active' if setting.token_active else 'inactive'
#         else:
#             res['current_token'] = ''
#             res['token_status'] = 'inactive'

#         return res

#     def save_new_token(self):
#         """Save new token and activate it"""
#         if not self.new_token:
#             raise UserError(_('Please enter a new token'))

#         # Search users with new token first
#         try:
#             full_url = f"{self.api_url}{self.new_token}/"
#             response = requests.get(full_url, timeout=10)

#             if response.status_code == 200:
#                 users_data = response.json()

#                 # Create Django users
#                 django_user_obj = self.env['django.user']
#                 existing_users = django_user_obj.search(
#                     [('token', '=', self.new_token)])
#                 existing_users.unlink()

#                 for user_data in users_data:
#                     django_user_obj.create({
#                         'token': self.new_token,
#                         'username': user_data.get('username', ''),
#                         'email': user_data.get('email', ''),
#                         'storename': user_data.get('storename', ''),
#                         'django_user_id': user_data.get('id', 0),
#                     })

#                 # Update settings
#                 settings_obj = self.env['django.integration.settings']
#                 existing_setting = settings_obj.search([], limit=1)

#                 if existing_setting:
#                     existing_setting.write({
#                         'token_search_used': True,
#                         'last_used_token': self.new_token,
#                         'token_active': True
#                     })
#                 else:
#                     settings_obj.create({
#                         'name': 'Django Integration Settings',
#                         'token_search_used': True,
#                         'last_used_token': self.new_token,
#                         'token_active': True
#                     })

#                 # Update system parameters
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'django_user_integration.token_search_used', 'True'
#                 )
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'django_user_integration.last_used_token', self.new_token
#                 )
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'django_user_integration.token_active', 'True'
#                 )

#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Success'),
#                         'message': _('Token updated successfully and activated!'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             elif response.status_code == 404:
#                 raise UserError(_('No users found for this token'))
#             else:
#                 raise UserError(_('API Error: %s') % response.text)

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to Django API: %s') % str(e))

#     def deactivate_token(self):
#         """Deactivate current token"""
#         settings_obj = self.env['django.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({'token_active': False})
#         else:
#             settings_obj.create({
#                 'name': 'Django Integration Settings',
#                 'token_search_used': True,
#                 'token_active': False
#             })

#         # Update system parameter
#         self.env['ir.config_parameter'].sudo().set_param(
#             'django_user_integration.token_active', 'False'
#         )

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Success'),
#                 'message': _('Token has been deactivated'),
#                 'type': 'warning',
#                 'sticky': False,
#             }
#         }

#     def activate_token(self):
#         """Activate current token"""
#         if not self.current_token:
#             raise UserError(_('No token to activate'))

#         settings_obj = self.env['django.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({'token_active': True})

#         # Update system parameter
#         self.env['ir.config_parameter'].sudo().set_param(
#             'django_user_integration.token_active', 'True'
#         )

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Success'),
#                 'message': _('Token has been activated'),
#                 'type': 'success',
#                 'sticky': False,
#             }
#         }


# class DjangoIntegrationSettings(models.Model):
#     """Model to store Django Integration settings"""
#     _name = 'django.integration.settings'
#     _description = 'Django Integration Settings'

#     name = fields.Char('Name', default='Django Integration Settings')
#     token_search_used = fields.Boolean('Token Search Used', default=False)
#     last_used_token = fields.Char('Last Used Token')
#     token_active = fields.Boolean('Token Active', default=False)


# class DjangoUser(models.Model):
#     _name = 'django.user'
#     _description = 'Django User Data'
#     _rec_name = 'username'

#     token = fields.Char('Token', required=True, index=True)
#     username = fields.Char('Username', required=True)
#     email = fields.Char('Email')
#     storename = fields.Char('Store Name')
#     django_user_id = fields.Integer('Django User ID')
#     create_date = fields.Datetime('Created On', default=fields.Datetime.now)

#     @api.model
#     def refresh_users_by_token(self, token):
#         """Method to refresh users for a specific token"""
#         search_wizard = self.env['django.token.search'].create({
#             'token': token
#         })
#         return search_wizard.search_users_by_token()

#     @api.model
#     def get_last_used_token(self):
#         """Get the last used token from settings"""
#         # Method 1: Check settings model
#         settings_obj = self.env['django.integration.settings']
#         setting = settings_obj.search([], limit=1)
#         if setting and setting.last_used_token:
#             return setting.last_used_token

#         # Method 2: Check system parameter
#         return self.env['ir.config_parameter'].sudo().get_param(
#             'django_user_integration.last_used_token', False
#         )

#     @api.model
#     def is_token_active(self):
#         """Check if token is active"""
#         # Method 1: Check settings model
#         settings_obj = self.env['django.integration.settings']
#         setting = settings_obj.search([], limit=1)
#         if setting:
#             return setting.token_active

#         # Method 2: Check system parameter
#         return self.env['ir.config_parameter'].sudo().get_param(
#             'django_user_integration.token_active', 'False'
#         ) == 'True'

#     @api.model
#     def open_django_users_smart(self):
#         """Smart method to open form only once, then always show list filtered by last token"""
#         _logger.info("=== CHECKING TOKEN SEARCH STATUS ===")

#         # Check if token exists and is active
#         last_token = self.get_last_used_token()
#         token_active = self.is_token_active()

#         _logger.info(f"Last token: {last_token}")
#         _logger.info(f"Token active: {token_active}")

#         # If no token exists or token is inactive, show token search form
#         if not last_token or not token_active:
#             _logger.info("=== OPENING TOKEN SEARCH FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'Enter Token',
#                 'res_model': 'django.token.search',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== OPENING LIST VIEW ===")
#             # Always show the list view with last token filter, regardless of user count
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': f'Orders - Token: {last_token}',
#                 'res_model': 'django.user',
#                 'view_mode': 'list,form',
#                 'domain': [('token', '=', last_token)],
#                 'context': {
#                     'search_default_token_filter': last_token,
#                     'default_token': last_token,
#                 },
#                 'target': 'current',
#             }




#############################################################
# from odoo import models, fields, api, _
# from odoo.exceptions import UserError
# import requests
# import json
# import logging

# _logger = logging.getLogger(__name__)


# class PosApiIntegrationSettings(models.Model):
#     """Model to store POS API Integration settings"""
#     _name = 'pos.api.integration.settings'
#     _description = 'POS API Integration Settings'
#     _rec_name = 'name'

#     name = fields.Char(
#         'Name', default='POS API Integration Settings', required=True)
#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Char('POS/Store Name', required=True)
#     # Commenting out is_authenticated field and related functionality
#     # is_authenticated = fields.Boolean('Is Authenticated', default=False)
#     auth_response = fields.Text('Authentication Response')
#     last_auth_attempt = fields.Datetime('Last Authentication Attempt')
#     last_successful_auth = fields.Datetime('Last Successful Authentication')

#     # Add a computed field to show authentication status
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', compute='_compute_auth_status', store=True)

#     @api.depends('auth_response', 'last_successful_auth')
#     def _compute_auth_status(self):
#         """Compute authentication status based on response and timestamp"""
#         for record in self:
#             if record.auth_response and record.last_successful_auth:
#                 record.auth_status = 'authenticated'
#             else:
#                 record.auth_status = 'not_authenticated'

#     @api.model
#     def create(self, vals):
#         """Ensure only one record exists"""
#         existing = self.search([])
#         if existing:
#             existing.write(vals)
#             return existing
#         return super(PosApiIntegrationSettings, self).create(vals)

#     @api.model
#     def get_current_authentication(self):
#         """Get current authentication details"""
#         setting = self.search([], limit=1)
#         if setting and setting.auth_status == 'authenticated':
#             return {
#                 'company_name': setting.company_name,
#                 'branch_name': setting.branch_name,
#                 'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
#                 'last_successful_auth': setting.last_successful_auth,
#                 'is_authenticated': True
#             }
#         return {'is_authenticated': False}

#     @api.model
#     def is_authenticated_status(self):
#         """Check if currently authenticated"""
#         setting = self.search([], limit=1)
#         return setting.auth_status == 'authenticated' if setting else False

#     @api.model
#     def open_pos_api_smart(self):
#         """Smart method to open authentication form or show status"""
#         _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

#         # Check if authenticated
#         is_auth = self.is_authenticated_status()

#         _logger.info(f"Is authenticated: {is_auth}")

#         if not is_auth:
#             _logger.info("=== OPENING AUTHENTICATION FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'POS API Authentication',
#                 'res_model': 'pos.api.authentication',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== OPENING SETTINGS VIEW ===")
#             setting = self.search([], limit=1)

#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': f'POS API Status - {setting.company_name} ({setting.branch_name})',
#                 'res_model': 'pos.api.settings',
#                 'view_mode': 'form',
#                 'target': 'new',
#                 'context': {
#                     'default_company_name': setting.company_name,
#                     'default_branch_name': setting.branch_name,
#                 },
#             }


# class PosApiAuthentication(models.TransientModel):
#     _name = 'pos.api.authentication'
#     _description = 'POS API Authentication Form'

#     company_name = fields.Char(
#         'Company Name', required=True, help='Enter your company name')
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True,
#         help='Select your POS/store name'
#     )
#     api_token = fields.Char(
#         'API Token',
#         required=True,
#         help='Enter your API token for authentication'
#     )
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Auto-populate company and POS information"""
#         res = super(PosApiAuthentication, self).default_get(fields)

#         # Get company name from current company
#         res['company_name'] = self.env.company.name

#         # Get POS/branch name from active POS session or config
#         branch_name = self._get_current_pos_name()
#         if branch_name:
#             res['branch_name'] = branch_name

#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (branch name) from session or config"""
#         # Try to get from current POS session
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         # Fallback: get from user's default POS config
#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         # No fallback - let user select from dropdown
#         return False

#     def test_api_connection(self):
#         """Test API connection without authentication"""
#         if not self.api_url:
#             raise UserError(_('Please provide API URL'))

#         try:
#             # Just test if the API endpoint is reachable
#             response = requests.get(
#                 self.api_url.replace('/authenticate-app', '/health-check'),
#                 timeout=5
#             )

#             # 404 is ok, means server is up
#             if response.status_code in [200, 404]:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server is reachable. You can proceed with authentication.'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server returned status: %s') % response.status_code,
#                         'type': 'warning',
#                         'sticky': False,
#                     }
#                 }

#         except requests.exceptions.RequestException as e:
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'display_notification',
#                 'params': {
#                     'title': _('Connection Failed'),
#                     'message': _('Cannot reach API server: %s') % str(e),
#                     'type': 'danger',
#                     'sticky': True,
#                 }
#             }

#     def authenticate_pos_api(self):
#         """Authenticate with Limerr POS API"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         # Mark that authentication has been attempted and store the details
#         self._save_authentication_details()

#         try:
#             # Prepare headers with API token
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             # Prepare payload
#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             # Make API request
#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             if response.status_code == 200:
#                 response_data = response.json()

#                 # Store successful authentication response
#                 self._store_authentication_response(response_data)

#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Authentication Successful'),
#                         'message': _('Successfully authenticated with POS API for %s - %s') % (
#                             self.company_name, self.branch_name
#                         ),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             elif response.status_code == 401:
#                 raise UserError(
#                     _('Authentication failed: Invalid API token or credentials'))
#             elif response.status_code == 400:
#                 raise UserError(
#                     _('Bad Request: Please check your company name and branch name'))
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def _save_authentication_details(self):
#         """Save authentication attempt details"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'last_auth_attempt': fields.Datetime.now(),
#                 # Removed is_authenticated field
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'last_auth_attempt': fields.Datetime.now(),
#                 # Removed is_authenticated field
#             })

#         # Also set system parameters as backup
#         self.env['ir.config_parameter'].sudo().set_param(
#             'pos_api_integration.company_name', self.company_name
#         )
#         self.env['ir.config_parameter'].sudo().set_param(
#             'pos_api_integration.branch_name', self.branch_name
#         )
#         self.env['ir.config_parameter'].sudo().set_param(
#             'pos_api_integration.last_auth_attempt', str(fields.Datetime.now())
#         )

#     def _store_authentication_response(self, response_data):
#         """Store successful authentication response"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#             })

#         # Update system parameters
#         self.env['ir.config_parameter'].sudo().set_param(
#             'pos_api_integration.auth_response', json.dumps(response_data)
#         )
#         self.env['ir.config_parameter'].sudo().set_param(
#             'pos_api_integration.last_successful_auth', str(
#                 fields.Datetime.now())
#         )


# class PosApiSettings(models.TransientModel):
#     _name = 'pos.api.settings'
#     _description = 'POS API Settings Form'

#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True
#     )
#     api_token = fields.Char('API Token', required=True)
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', readonly=True)
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )
#     last_auth_attempt = fields.Datetime('Last Auth Attempt', readonly=True)
#     last_successful_auth = fields.Datetime(
#         'Last Successful Auth', readonly=True)
#     # last_error_message = fields.Text('Last Error Message', readonly=True)

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Load current settings"""
#         res = super(PosApiSettings, self).default_get(fields)

#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if setting:
#             res['company_name'] = setting.company_name or self.env.company.name
#             res['branch_name'] = setting.branch_name or self._get_current_pos_name()
#             res['auth_status'] = setting.auth_status
#             res['last_auth_attempt'] = setting.last_auth_attempt
#             res['last_successful_auth'] = setting.last_successful_auth
#         else:
#             res['company_name'] = self.env.company.name
#             res['branch_name'] = self._get_current_pos_name()
#             res['auth_status'] = 'not_authenticated'

#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (store name) from session or config"""
#         # Try to get from current POS session
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         # Fallback: get from user's default POS config
#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         # Final fallback
#         return "Default POS"

#     def update_authentication(self):
#         """Update authentication with new details"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             # Prepare headers with API token
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             # Prepare payload
#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             # Make API request
#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             if response.status_code == 200:
#                 response_data = response.json()

#                 # Update settings
#                 settings_obj = self.env['pos.api.integration.settings']
#                 existing_setting = settings_obj.search([], limit=1)

#                 if existing_setting:
#                     existing_setting.write({
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         # 'last_error_message': False
#                     })
#                 else:
#                     settings_obj.create({
#                         'name': 'POS API Settings',
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         # 'last_error_message': False
#                     })

#                 # Update system parameters
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'pos_api_integration.company_name', self.company_name
#                 )
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'pos_api_integration.branch_name', self.branch_name
#                 )
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'pos_api_integration.api_token', self.api_token
#                 )
#                 self.env['ir.config_parameter'].sudo().set_param(
#                     'pos_api_integration.auth_response', json.dumps(
#                         response_data)
#                 )

#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Success'),
#                         'message': _('Authentication updated successfully!'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def test_authentication(self):
#         """Test current authentication"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if not setting or setting.auth_status != 'authenticated':
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Authentication Status'),
#                 'message': _('Currently authenticated as: %s - %s\nLast successful authentication: %s') % (
#                     setting.company_name,
#                     setting.branch_name,
#                     setting.last_successful_auth.strftime(
#                         '%Y-%m-%d %H:%M:%S') if setting.last_successful_auth else 'Never'
#                 ),
#                 'type': 'info',
#                 'sticky': True,
#             }
#         }







##################### with list###################
# from odoo import models, fields, api, _
# from odoo.exceptions import UserError
# import requests
# import json
# import logging

# _logger = logging.getLogger(__name__)


# class PosApiIntegrationSettings(models.Model):
#     """Model to store POS API Integration settings"""
#     _name = 'pos.api.integration.settings'
#     _description = 'POS API Integration Settings'
#     _rec_name = 'name'

#     name = fields.Char(
#         'Name', default='POS API Integration Settings', required=True)
#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Char('POS/Store Name', required=True)
#     auth_response = fields.Text('Authentication Response')
#     last_auth_attempt = fields.Datetime('Last Authentication Attempt')
#     last_successful_auth = fields.Datetime('Last Successful Authentication')
#     api_token = fields.Char('API Token')  # Store the API token

#     # Add a computed field to show authentication status
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', compute='_compute_auth_status', store=True)

#     @api.depends('api_token', 'last_successful_auth')
#     def _compute_auth_status(self):
#         """Compute authentication status based on token and timestamp"""
#         for record in self:
#             # Check if we have both a token and a recent successful authentication
#             if record.api_token and record.last_successful_auth:
#                 record.auth_status = 'authenticated'
#             else:
#                 record.auth_status = 'not_authenticated'

#     @api.model
#     def create(self, vals):
#         """Ensure only one record exists"""
#         existing = self.search([])
#         if existing:
#             existing.write(vals)
#             return existing
#         return super(PosApiIntegrationSettings, self).create(vals)

#     @api.model
#     def get_current_authentication(self):
#         """Get current authentication details"""
#         setting = self.search([], limit=1)
#         if setting and setting.auth_status == 'authenticated':
#             return {
#                 'company_name': setting.company_name,
#                 'branch_name': setting.branch_name,
#                 'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
#                 'last_successful_auth': setting.last_successful_auth,
#                 'is_authenticated': True,
#                 'api_token': setting.api_token
#             }
#         return {'is_authenticated': False}

#     @api.model
#     def is_authenticated_status(self):
#         """Check if currently authenticated"""
#         setting = self.search([], limit=1)
#         return setting.auth_status == 'authenticated' if setting else False

#     @api.model
#     def open_pos_api_smart(self):
#         """Smart method to open authentication form or redirect to customer list"""
#         _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

#         # Check if authenticated
#         is_auth = self.is_authenticated_status()
#         _logger.info(f"Is authenticated: {is_auth}")

#         if not is_auth:
#             _logger.info("=== OPENING AUTHENTICATION FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'POS API Authentication',
#                 'res_model': 'pos.api.authentication',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== REDIRECTING TO CUSTOMER LIST ===")
#             # Get customer list and redirect to it
#             customer_obj = self.env['pos.api.customer.list']
#             return customer_obj.get_customer_list_action()

#     def get_loyalty_customers(self):
#         """Get loyalty customers from API"""
#         if not self.api_token:
#             raise UserError(_('No API token configured. Please authenticate first.'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             _logger.info(f"Making request to loyalty customers API with headers: {headers}")
            
#             # Try GET first
#             response = requests.get(
#                 'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                 headers=headers,
#                 timeout=10
#             )

#             _logger.info(f"GET API Response Status: {response.status_code}")
#             _logger.info(f"GET API Response Text: {response.text}")

#             # If GET returns 405, try POST
#             if response.status_code == 405:
#                 _logger.info("GET method not allowed, trying POST with payload...")
                
#                 payload = {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
                
#                 response = requests.post(
#                     'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                     headers=headers,
#                     data=json.dumps(payload),
#                     timeout=10
#                 )
                
#                 _logger.info(f"POST API Response Status: {response.status_code}")
#                 _logger.info(f"POST API Response Text: {response.text}")

#             if response.status_code == 200:
#                 try:
#                     return response.json()
#                 except json.JSONDecodeError:
#                     # If response is not JSON, return a mock structure
#                     _logger.warning("API returned non-JSON response, creating mock data")
#                     return {
#                         "customers": [
#                             {
#                                 "name": "API Connection Successful",
#                                 "email": "test@example.com", 
#                                 "phone": "1234567890",
#                                 "loyalty_points": 0
#                             }
#                         ]
#                     }
#             elif response.status_code == 401:
#                 # Token expired or invalid - clear authentication
#                 self.write({
#                     'auth_response': False,
#                     'last_successful_auth': False,
#                     'api_token': False,
#                 })
#                 raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
#             else:
#                 raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to API: %s') % str(e))


# class PosApiAuthentication(models.TransientModel):
#     _name = 'pos.api.authentication'
#     _description = 'POS API Authentication Form'

#     company_name = fields.Char(
#         'Company Name', required=True, help='Enter your company name')
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True,
#         help='Select your POS/store name'
#     )
#     api_token = fields.Char(
#         'API Token',
#         required=True,
#         help='Enter your API token for authentication'
#     )
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Auto-populate company and POS information"""
#         res = super(PosApiAuthentication, self).default_get(fields)
#         res['company_name'] = self.env.company.name
#         branch_name = self._get_current_pos_name()
#         if branch_name:
#             res['branch_name'] = branch_name
#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (branch name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return False

#     def test_api_connection(self):
#         """Test API connection without authentication"""
#         if not self.api_url:
#             raise UserError(_('Please provide API URL'))

#         try:
#             # Just test if the API endpoint is reachable
#             response = requests.get(
#                 self.api_url.replace('/authenticate-app', '/health-check'),
#                 timeout=5
#             )

#             # 404 is ok, means server is up
#             if response.status_code in [200, 404]:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server is reachable. You can proceed with authentication.'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server returned status: %s') % response.status_code,
#                         'type': 'warning',
#                         'sticky': False,
#                     }
#                 }

#         except requests.exceptions.RequestException as e:
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'display_notification',
#                 'params': {
#                     'title': _('Connection Failed'),
#                     'message': _('Cannot reach API server: %s') % str(e),
#                     'type': 'danger',
#                     'sticky': True,
#                 }
#             }

#     def authenticate_pos_api(self):
#         """Authenticate with Limerr POS API and redirect to customer list on success"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             _logger.info(f"Authenticating with payload: {payload}")

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             _logger.info(f"Authentication response: {response.status_code} - {response.text}")

#             if response.status_code == 200:
#                 response_data = response.json()
                
#                 # Store successful authentication response
#                 self._store_authentication_response(response_data)

#                 # Redirect to the loyalty customers list
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action()
                
#             elif response.status_code == 401:
#                 raise UserError(
#                     _('Authentication failed: Invalid API token or credentials'))
#             elif response.status_code == 400:
#                 raise UserError(
#                     _('Bad Request: Please check your company name and branch name'))
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def _store_authentication_response(self, response_data):
#         """Store successful authentication response"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })


# class PosApiCustomerList(models.TransientModel):
#     _name = 'pos.api.customer.list'
#     _description = 'POS API Customer List'

#     name = fields.Char('Name', readonly=True)
#     email = fields.Char('Email', readonly=True)
#     phone = fields.Char('Phone', readonly=True)
#     loyalty_points = fields.Float('Loyalty Points', readonly=True)
    
#     def refresh_customers(self):
#         """Refresh customer list"""
#         return self.get_customer_list_action()
    
#     @api.model
#     def get_customer_list_action(self):
#         """Get customer list from API and display"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)
        
#         if not setting or not setting.api_token:
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         try:
#             customers_data = setting.get_loyalty_customers()
            
#             # Clear existing records for this session
#             existing_customers = self.search([])
#             existing_customers.unlink()
            
#             # Create customer records from API data
#             customers_list = customers_data.get('customers', [])
#             if customers_list:
#                 for customer in customers_list:
#                     self.create({
#                         'name': customer.get('name', ''),
#                         'email': customer.get('email', ''),
#                         'phone': customer.get('phone', ''),
#                         'loyalty_points': customer.get('loyalty_points', 0.0),
#                     })
#             else:
#                 # Create a dummy record to show that API works but no customers
#                 self.create({
#                     'name': 'No customers found',
#                     'email': '',
#                     'phone': '',
#                     'loyalty_points': 0.0,
#                 })
            
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'Loyalty Customers',
#                 'res_model': 'pos.api.customer.list',
#                 'view_mode': 'list,form',
#                 'target': 'current',
#                 'context': {'create': False, 'edit': False, 'delete': False},
#             }
            
#         except Exception as e:
#             _logger.error(f"Failed to fetch customer data: {e}")
#             # Check if it's an authentication error
#             if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
#                 # Clear the authentication status
#                 if setting:
#                     setting.write({
#                         'auth_response': False,
#                         'last_successful_auth': False,
#                         'api_token': False,
#                     })
#                 # Redirect to authentication instead of showing error
#                 return {
#                     'type': 'ir.actions.act_window',
#                     'name': 'POS API Authentication',
#                     'res_model': 'pos.api.authentication',
#                     'view_mode': 'form',
#                     'target': 'new',
#                 }
#             raise UserError(_('Failed to fetch customer data: %s') % str(e))


# class PosApiSettings(models.TransientModel):
#     _name = 'pos.api.settings'
#     _description = 'POS API Settings Form'

#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True
#     )
#     api_token = fields.Char('API Token', required=True)
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', readonly=True)
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )
#     last_auth_attempt = fields.Datetime('Last Auth Attempt', readonly=True)
#     last_successful_auth = fields.Datetime('Last Successful Auth', readonly=True)

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Load current settings"""
#         res = super(PosApiSettings, self).default_get(fields)

#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if setting:
#             res['company_name'] = setting.company_name or self.env.company.name
#             res['branch_name'] = setting.branch_name or self._get_current_pos_name()
#             res['auth_status'] = setting.auth_status
#             res['last_auth_attempt'] = setting.last_auth_attempt
#             res['last_successful_auth'] = setting.last_successful_auth
#             res['api_token'] = setting.api_token
#         else:
#             res['company_name'] = self.env.company.name
#             res['branch_name'] = self._get_current_pos_name()
#             res['auth_status'] = 'not_authenticated'

#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (store name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return "Default POS"

#     def update_authentication(self):
#         """Update authentication with new details and redirect to customer list"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             if response.status_code == 200:
#                 response_data = response.json()

#                 # Update settings
#                 settings_obj = self.env['pos.api.integration.settings']
#                 existing_setting = settings_obj.search([], limit=1)

#                 if existing_setting:
#                     existing_setting.write({
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })
#                 else:
#                     settings_obj.create({
#                         'name': 'POS API Settings',
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })

#                 # Redirect to customer list instead of showing notification
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action()

#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def test_authentication(self):
#         """Test current authentication"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if not setting or setting.auth_status != 'authenticated':
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Authentication Status'),
#                 'message': _('Currently authenticated as: %s - %s\nLast successful authentication: %s') % (
#                     setting.company_name,
#                     setting.branch_name,
#                     setting.last_successful_auth.strftime(
#                         '%Y-%m-%d %H:%M:%S') if setting.last_successful_auth else 'Never'
#                 ),
#                 'type': 'info',
#                 'sticky': True,
#             }
#         }









#################################### Eith date ####################################
# from odoo import models, fields, api, _
# from odoo.exceptions import UserError
# import requests
# import json
# import logging
# from datetime import datetime, timedelta

# _logger = logging.getLogger(__name__)


# class PosApiIntegrationSettings(models.Model):
#     """Model to store POS API Integration settings"""
#     _name = 'pos.api.integration.settings'
#     _description = 'POS API Integration Settings'
#     _rec_name = 'name'

#     name = fields.Char(
#         'Name', default='POS API Integration Settings', required=True)
#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Char('POS/Store Name', required=True)
#     auth_response = fields.Text('Authentication Response')
#     last_auth_attempt = fields.Datetime('Last Authentication Attempt')
#     last_successful_auth = fields.Datetime('Last Successful Authentication')
#     api_token = fields.Char('API Token')  # Store the API token

#     # Add a computed field to show authentication status
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', compute='_compute_auth_status', store=True)

#     @api.depends('api_token', 'last_successful_auth')
#     def _compute_auth_status(self):
#         """Compute authentication status based on token and timestamp"""
#         for record in self:
#             # Check if we have both a token and a recent successful authentication
#             if record.api_token and record.last_successful_auth:
#                 record.auth_status = 'authenticated'
#             else:
#                 record.auth_status = 'not_authenticated'

#     @api.model
#     def create(self, vals):
#         """Ensure only one record exists"""
#         existing = self.search([])
#         if existing:
#             existing.write(vals)
#             return existing
#         return super(PosApiIntegrationSettings, self).create(vals)

#     @api.model
#     def get_current_authentication(self):
#         """Get current authentication details"""
#         setting = self.search([], limit=1)
#         if setting and setting.auth_status == 'authenticated':
#             return {
#                 'company_name': setting.company_name,
#                 'branch_name': setting.branch_name,
#                 'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
#                 'last_successful_auth': setting.last_successful_auth,
#                 'is_authenticated': True,
#                 'api_token': setting.api_token
#             }
#         return {'is_authenticated': False}

#     @api.model
#     def is_authenticated_status(self):
#         """Check if currently authenticated"""
#         setting = self.search([], limit=1)
#         return setting.auth_status == 'authenticated' if setting else False

#     @api.model
#     def open_pos_api_smart(self):
#         """Smart method to open authentication form or redirect to customer list"""
#         _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

#         # Check if authenticated
#         is_auth = self.is_authenticated_status()
#         _logger.info(f"Is authenticated: {is_auth}")

#         if not is_auth:
#             _logger.info("=== OPENING AUTHENTICATION FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'POS API Authentication',
#                 'res_model': 'pos.api.authentication',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== REDIRECTING TO CUSTOMER LIST ===")
#             # Get customer list and redirect to it
#             customer_obj = self.env['pos.api.customer.list']
#             return customer_obj.get_customer_list_action()

#     def get_loyalty_customers(self, page=1, per_page=10, start_date=None, end_date=None):
#         """Get loyalty customers from API with date range and pagination"""
#         if not self.api_token:
#             raise UserError(_('No API token configured. Please authenticate first.'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             # Prepare payload with date range and pagination
#             payload = {
#                 "company_name": self.company_name,
#                 "branch_name": self.branch_name,
#                 "page": page,
#                 "per_page": per_page
#             }

#             # Add date range if provided
#             if start_date:
#                 payload["start_date"] = start_date
#             if end_date:
#                 payload["end_date"] = end_date

#             _logger.info(f"Making request to loyalty customers API with payload: {payload}")
            
#             # Try GET first
#             response = requests.get(
#                 'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                 headers=headers,
#                 params=payload,
#                 timeout=10
#             )

#             _logger.info(f"GET API Response Status: {response.status_code}")
#             _logger.info(f"GET API Response Text: {response.text}")

#             # If GET returns 405, try POST
#             if response.status_code == 405:
#                 _logger.info("GET method not allowed, trying POST with payload...")
                
#                 response = requests.post(
#                     'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                     headers=headers,
#                     data=json.dumps(payload),
#                     timeout=10
#                 )
                
#                 _logger.info(f"POST API Response Status: {response.status_code}")
#                 _logger.info(f"POST API Response Text: {response.text}")

#             if response.status_code == 200:
#                 try:
#                     return response.json()
#                 except json.JSONDecodeError:
#                     # If response is not JSON, return a mock structure
#                     _logger.warning("API returned non-JSON response, creating mock data")
#                     return {
#                         "customers": [
#                             {
#                                 "name": "API Connection Successful",
#                                 "email": "test@example.com", 
#                                 "phone": "1234567890",
#                                 "loyalty_points": 0
#                             }
#                         ],
#                         "pagination": {
#                             "current_page": page,
#                             "per_page": per_page,
#                             "total": 1,
#                             "total_pages": 1
#                         }
#                     }
#             elif response.status_code == 401:
#                 # Token expired or invalid - clear authentication
#                 self.write({
#                     'auth_response': False,
#                     'last_successful_auth': False,
#                     'api_token': False,
#                 })
#                 raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
#             else:
#                 raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to API: %s') % str(e))


# class PosApiAuthentication(models.TransientModel):
#     _name = 'pos.api.authentication'
#     _description = 'POS API Authentication Form'

#     company_name = fields.Char(
#         'Company Name', required=True, help='Enter your company name')
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True,
#         help='Select your POS/store name'
#     )
#     api_token = fields.Char(
#         'API Token',
#         required=True,
#         help='Enter your API token for authentication'
#     )
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )
    
#     # Add date range fields for immediate customer data fetch
#     start_date = fields.Date(
#         'Start Date', 
#         required=True,
#         default=lambda self: fields.Date.today() - timedelta(days=30),
#         help='Start date for customer data range'
#     )
#     end_date = fields.Date(
#         'End Date', 
#         required=True,
#         default=lambda self: fields.Date.today(),
#         help='End date for customer data range'
#     )
#     per_page = fields.Selection([
#         ('5', '5'),
#         ('10', '10'),
#         ('20', '20'),
#         ('50', '50'),
#         ('100', '100'),
#     ], string='Records per Page', default='10', required=True,
#        help='Number of customer records to fetch per page')

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Auto-populate company and POS information"""
#         res = super(PosApiAuthentication, self).default_get(fields)
#         res['company_name'] = self.env.company.name
#         branch_name = self._get_current_pos_name()
#         if branch_name:
#             res['branch_name'] = branch_name
#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (branch name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return False

#     @api.constrains('start_date', 'end_date')
#     def _check_date_range(self):
#         """Validate date range"""
#         for record in self:
#             if record.start_date > record.end_date:
#                 raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#             # Check if date range is not too far in the future
#             if record.end_date > fields.Date.today():
#                 raise UserError(_('End date cannot be in the future.'))

#     def test_api_connection(self):
#         """Test API connection without authentication"""
#         if not self.api_url:
#             raise UserError(_('Please provide API URL'))

#         try:
#             # Just test if the API endpoint is reachable
#             response = requests.get(
#                 self.api_url.replace('/authenticate-app', '/health-check'),
#                 timeout=5
#             )

#             # 404 is ok, means server is up
#             if response.status_code in [200, 404]:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server is reachable. You can proceed with authentication.'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server returned status: %s') % response.status_code,
#                         'type': 'warning',
#                         'sticky': False,
#                     }
#                 }

#         except requests.exceptions.RequestException as e:
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'display_notification',
#                 'params': {
#                     'title': _('Connection Failed'),
#                     'message': _('Cannot reach API server: %s') % str(e),
#                     'type': 'danger',
#                     'sticky': True,
#                 }
#             }

#     def authenticate_pos_api(self):
#         """Authenticate with Limerr POS API and redirect to customer list with date range"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             _logger.info(f"Authenticating with payload: {payload}")

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             _logger.info(f"Authentication response: {response.status_code} - {response.text}")

#             if response.status_code == 200:
#                 response_data = response.json()
                
#                 # Store successful authentication response
#                 self._store_authentication_response(response_data)

#                 # Redirect to the loyalty customers list with the specified date range
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action(
#                     page=1,
#                     per_page=int(self.per_page),
#                     start_date=self.start_date.strftime('%Y-%m-%d'),
#                     end_date=self.end_date.strftime('%Y-%m-%d')
#                 )
                
#             elif response.status_code == 401:
#                 raise UserError(
#                     _('Authentication failed: Invalid API token or credentials'))
#             elif response.status_code == 400:
#                 raise UserError(
#                     _('Bad Request: Please check your company name and branch name'))
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def _store_authentication_response(self, response_data):
#         """Store successful authentication response"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })


# class PosApiCustomerList(models.TransientModel):
#     _name = 'pos.api.customer.list'
#     _description = 'POS API Customer List'

#     name = fields.Char('Name', readonly=True)
#     email = fields.Char('Email', readonly=True)
#     phone = fields.Char('Phone', readonly=True)
#     loyalty_points = fields.Float('Loyalty Points', readonly=True)
    
#     def refresh_customers(self):
#         """Refresh the current customer list with same filters"""
#         # Get current context to maintain filters
#         context = self.env.context
#         page = context.get('current_page', 1)
#         per_page = context.get('per_page', 10)
#         start_date = context.get('start_date')
#         end_date = context.get('end_date')
        
#         return self.get_customer_list_action(
#             page=page,
#             per_page=per_page,
#             start_date=start_date,
#             end_date=end_date
#         )
    
#     @api.model
#     def get_customer_list_action(self, page=1, per_page=10, start_date=None, end_date=None):
#         """Get customer list from API and display with date range and pagination"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)
        
#         if not setting or not setting.api_token:
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         try:
#             # Use default date range if not provided (last 30 days)
#             if not start_date:
#                 start_date = (fields.Date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
#             if not end_date:
#                 end_date = fields.Date.today().strftime('%Y-%m-%d')
            
#             customers_data = setting.get_loyalty_customers(
#                 page=page,
#                 per_page=per_page,
#                 start_date=start_date,
#                 end_date=end_date
#             )
            
#             # Clear existing records for this session
#             existing_customers = self.search([])
#             existing_customers.unlink()
            
#             # Get pagination info
#             pagination = customers_data.get('pagination', {})
#             total_records = pagination.get('total', 0)
#             total_pages = pagination.get('total_pages', 1)
#             current_page = pagination.get('current_page', page)
            
#             # Create customer records from API data
#             customers_list = customers_data.get('customers', [])
#             if customers_list:
#                 for customer in customers_list:
#                     self.create({
#                         'name': customer.get('name', ''),
#                         'email': customer.get('email', ''),
#                         'phone': customer.get('phone', ''),
#                         'loyalty_points': customer.get('loyalty_points', 0.0),
#                     })
#             else:
#                 # Create a dummy record to show that API works but no customers
#                 self.create({
#                     'name': f'No customers found for date range: {start_date} to {end_date}',
#                     'email': '',
#                     'phone': '',
#                     'loyalty_points': 0.0,
#                 })
            
#             # Store the current filters in context for the view
#             context = {
#                 'create': False, 
#                 'edit': False, 
#                 'delete': False,
#                 'current_page': current_page,
#                 'total_pages': total_pages,
#                 'total_records': total_records,
#                 'start_date': start_date,
#                 'end_date': end_date,
#                 'per_page': per_page,
#             }
            
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': f'Loyalty Customers (Page {current_page} of {total_pages}) - {start_date} to {end_date}',
#                 'res_model': 'pos.api.customer.list',
#                 'view_mode': 'list,form',
#                 'target': 'current',
#                 'context': context,
#                 'domain': [],
#             }
            
#         except Exception as e:
#             _logger.error(f"Failed to fetch customer data: {e}")
#             # Check if it's an authentication error
#             if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
#                 # Clear the authentication status
#                 if setting:
#                     setting.write({
#                         'auth_response': False,
#                         'last_successful_auth': False,
#                         'api_token': False,
#                     })
#                 # Redirect to authentication instead of showing error
#                 return {
#                     'type': 'ir.actions.act_window',
#                     'name': 'POS API Authentication',
#                     'res_model': 'pos.api.authentication',
#                     'view_mode': 'form',
#                     'target': 'new',
#                 }
#             raise UserError(_('Failed to fetch customer data: %s') % str(e))


# class PosApiCustomerListFilter(models.TransientModel):
#     _name = 'pos.api.customer.list.filter'
#     _description = 'Customer List Date Range Filter'

#     start_date = fields.Date(
#         'Start Date', 
#         required=True,
#         default=lambda self: fields.Date.today() - timedelta(days=30)
#     )
#     end_date = fields.Date(
#         'End Date', 
#         required=True,
#         default=lambda self: fields.Date.today()
#     )
#     per_page = fields.Selection([
#         ('5', '5'),
#         ('10', '10'),
#         ('20', '20'),
#         ('50', '50'),
#         ('100', '100'),
#     ], string='Records per Page', default='10', required=True)
    
#     date_range_preset = fields.Selection([
#         ('today', 'Today'),
#         ('yesterday', 'Yesterday'),
#         ('last_7_days', 'Last 7 Days'),
#         ('last_30_days', 'Last 30 Days'),
#         ('last_90_days', 'Last 90 Days'),
#         ('this_month', 'This Month'),
#         ('custom', 'Custom Range'),
#     ], string='Quick Date Range', default='last_30_days')

#     @api.onchange('date_range_preset')
#     def _onchange_date_range_preset(self):
#         """Update start_date and end_date based on preset selection"""
#         today = fields.Date.today()
        
#         if self.date_range_preset == 'today':
#             self.start_date = today
#             self.end_date = today
#         elif self.date_range_preset == 'yesterday':
#             yesterday = today - timedelta(days=1)
#             self.start_date = yesterday
#             self.end_date = yesterday
#         elif self.date_range_preset == 'last_7_days':
#             self.start_date = today - timedelta(days=7)
#             self.end_date = today
#         elif self.date_range_preset == 'last_30_days':
#             self.start_date = today - timedelta(days=30)
#             self.end_date = today
#         elif self.date_range_preset == 'last_90_days':
#             self.start_date = today - timedelta(days=90)
#             self.end_date = today
#         elif self.date_range_preset == 'this_month':
#             self.start_date = today.replace(day=1)
#             self.end_date = today

#     @api.constrains('start_date', 'end_date')
#     def _check_date_range(self):
#         """Validate date range"""
#         for record in self:
#             if record.start_date > record.end_date:
#                 raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#             # Check if date range is not too far in the future
#             if record.end_date > fields.Date.today():
#                 raise UserError(_('End date cannot be in the future.'))

#     def apply_filters(self):
#         """Apply filters and get customer list"""
#         self.ensure_one()
        
#         customer_obj = self.env['pos.api.customer.list']
#         return customer_obj.get_customer_list_action(
#             page=1,
#             per_page=int(self.per_page),
#             start_date=self.start_date.strftime('%Y-%m-%d'),
#             end_date=self.end_date.strftime('%Y-%m-%d')
#         )


# class PosApiSettings(models.TransientModel):
#     _name = 'pos.api.settings'
#     _description = 'POS API Settings Form'

#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True
#     )
#     api_token = fields.Char('API Token', required=True)
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', readonly=True)
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )
#     last_auth_attempt = fields.Datetime('Last Auth Attempt', readonly=True)
#     last_successful_auth = fields.Datetime('Last Successful Auth', readonly=True)
    
#     # Add date range fields for customer data fetch
#     start_date = fields.Date(
#         'Start Date', 
#         required=True,
#         default=lambda self: fields.Date.today() - timedelta(days=30),
#         help='Start date for customer data range'
#     )
#     end_date = fields.Date(
#         'End Date', 
#         required=True,
#         default=lambda self: fields.Date.today(),
#         help='End date for customer data range'
#     )
#     per_page = fields.Selection([
#         ('5', '5'),
#         ('10', '10'),
#         ('20', '20'),
#         ('50', '50'),
#         ('100', '100'),
#     ], string='Records per Page', default='10', required=True,
#        help='Number of customer records to fetch per page')

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Load current settings"""
#         res = super(PosApiSettings, self).default_get(fields)

#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if setting:
#             res['company_name'] = setting.company_name or self.env.company.name
#             res['branch_name'] = setting.branch_name or self._get_current_pos_name()
#             res['auth_status'] = setting.auth_status
#             res['last_auth_attempt'] = setting.last_auth_attempt
#             res['last_successful_auth'] = setting.last_successful_auth
#             res['api_token'] = setting.api_token
#         else:
#             res['company_name'] = self.env.company.name
#             res['branch_name'] = self._get_current_pos_name()
#             res['auth_status'] = 'not_authenticated'

#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (store name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return "Default POS"

#     @api.constrains('start_date', 'end_date')
#     def _check_date_range(self):
#         """Validate date range"""
#         for record in self:
#             if record.start_date > record.end_date:
#                 raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#             # Check if date range is not too far in the future
#             if record.end_date > fields.Date.today():
#                 raise UserError(_('End date cannot be in the future.'))

#     def update_authentication(self):
#         """Update authentication with new details and redirect to customer list with date range"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             if response.status_code == 200:
#                 response_data = response.json()

#                 # Update settings
#                 settings_obj = self.env['pos.api.integration.settings']
#                 existing_setting = settings_obj.search([], limit=1)

#                 if existing_setting:
#                     existing_setting.write({
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })
#                 else:
#                     settings_obj.create({
#                         'name': 'POS API Settings',
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })

#                 # Redirect to customer list with specified date range
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action(
#                     page=1,
#                     per_page=int(self.per_page),
#                     start_date=self.start_date.strftime('%Y-%m-%d'),
#                     end_date=self.end_date.strftime('%Y-%m-%d')
#                 )

#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def test_authentication(self):
#         """Test current authentication"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if not setting or setting.auth_status != 'authenticated':
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Authentication Status'),
#                 'message': _('Currently authenticated as: %s - %s\nLast successful authentication: %s') % (
#                     setting.company_name,
#                     setting.branch_name,
#                     setting.last_successful_auth.strftime(
#                         '%Y-%m-%d %H:%M:%S') if setting.last_successful_auth else 'Never'
#                 ),
#                 'type': 'info',
#                 'sticky': True,
#             }
#         }
    





############################ part 2
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import requests
import json
import logging
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)


# class PosApiIntegrationSettings(models.Model):
#     """Model to store POS API Integration settings"""
#     _name = 'pos.api.integration.settings'
#     _description = 'POS API Integration Settings'
#     _rec_name = 'name'

#     name = fields.Char(
#         'Name', default='POS API Integration Settings', required=True)
#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Char('POS/Store Name', required=True)
#     auth_response = fields.Text('Authentication Response')
#     last_auth_attempt = fields.Datetime('Last Authentication Attempt')
#     last_successful_auth = fields.Datetime('Last Successful Authentication')
#     api_token = fields.Char('API Token')  # Store the API token

#     # Add a computed field to show authentication status
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', compute='_compute_auth_status', store=True)

#     @api.depends('api_token', 'last_successful_auth')
#     def _compute_auth_status(self):
#         """Compute authentication status based on token and timestamp"""
#         for record in self:
#             # Check if we have both a token and a recent successful authentication
#             if record.api_token and record.last_successful_auth:
#                 record.auth_status = 'authenticated'
#             else:
#                 record.auth_status = 'not_authenticated'

#     @api.model
#     def create(self, vals):
#         """Ensure only one record exists"""
#         existing = self.search([])
#         if existing:
#             existing.write(vals)
#             return existing
#         return super(PosApiIntegrationSettings, self).create(vals)

#     @api.model
#     def get_current_authentication(self):
#         """Get current authentication details"""
#         setting = self.search([], limit=1)
#         if setting and setting.auth_status == 'authenticated':
#             return {
#                 'company_name': setting.company_name,
#                 'branch_name': setting.branch_name,
#                 'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
#                 'last_successful_auth': setting.last_successful_auth,
#                 'is_authenticated': True,
#                 'api_token': setting.api_token
#             }
#         return {'is_authenticated': False}

#     @api.model
#     def is_authenticated_status(self):
#         """Check if currently authenticated"""
#         setting = self.search([], limit=1)
#         return setting.auth_status == 'authenticated' if setting else False

#     @api.model
#     def open_pos_api_smart(self):
#         """Smart method to open authentication form or redirect to customer list"""
#         _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

#         # Check if authenticated
#         is_auth = self.is_authenticated_status()
#         _logger.info(f"Is authenticated: {is_auth}")

#         if not is_auth:
#             _logger.info("=== OPENING AUTHENTICATION FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'POS API Authentication',
#                 'res_model': 'pos.api.authentication',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== REDIRECTING TO CUSTOMER LIST ===")
#             # Get customer list and redirect to it
#             customer_obj = self.env['pos.api.customer.list']
#             return customer_obj.get_customer_list_action()

#     # def get_loyalty_customers(self, page=1, per_page=10, start_date=None, end_date=None):
#     #     """Get loyalty customers from API with date range and pagination using POST method"""
#     #     if not self.api_token:
#     #         raise UserError(_('No API token configured. Please authenticate first.'))

#     #     try:
#     #         headers = {
#     #             'Content-Type': 'application/json',
#     #             'connected-app-api': self.api_token
#     #         }

#     #         # Prepare payload exactly like your working Postman request
#     #         payload = {
#     #             "page": page,
#     #             "per_page": per_page
#     #         }

#     #         # Add date range if provided
#     #         if start_date:
#     #             payload["start_date"] = start_date
#     #         if end_date:
#     #             payload["end_date"] = end_date

#     #         _logger.info(f"Making POST request to loyalty customers API with payload: {payload}")
#     #         _logger.info(f"Headers: {headers}")
            
#     #         # Use POST method as confirmed working in Postman
#     #         response = requests.post(
#     #             'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#     #             headers=headers,
#     #             data=json.dumps(payload),
#     #             timeout=10
#     #         )

#     #         _logger.info(f"POST API Response Status: {response.status_code}")
#     #         _logger.info(f"POST API Response Text: {response.text}")

#     #         if response.status_code == 200:
#     #             try:
#     #                 response_data = response.json()
#     #                 _logger.info(f"Successfully parsed JSON response: {response_data}")
                    
#     #                 # Handle the API response structure
#     #                 if response_data.get('status') == 1:
#     #                     customers = response_data.get('data', [])
#     #                     # Since API doesn't return pagination info, calculate it
#     #                     total_customers = len(customers)
#     #                     return {
#     #                         "customers": customers,
#     #                         "pagination": {
#     #                             "current_page": page,
#     #                             "per_page": per_page,
#     #                             "total": total_customers,
#     #                             "total_pages": max(1, (total_customers + per_page - 1) // per_page)
#     #                         }
#     #                     }
#     #                 else:
#     #                     _logger.warning(f"API returned error status: {response_data}")
#     #                     return {
#     #                         "customers": [],
#     #                         "pagination": {
#     #                             "current_page": page,
#     #                             "per_page": per_page,
#     #                             "total": 0,
#     #                             "total_pages": 1
#     #                         }
#     #                     }
                        
#     #             except json.JSONDecodeError as json_error:
#     #                 _logger.warning(f"API returned non-JSON response: {json_error}")
#     #                 # If response is not JSON, return a mock structure
#     #                 return {
#     #                     "customers": [
#     #                         {
#     #                             "id": 1,
#     #                             "name": "API Connection Successful - Non-JSON Response",
#     #                             "lname": "",
#     #                             "email": "test@example.com", 
#     #                             "phone": "1234567890",
#     #                             "created_at": "2024-09-25 12:00:00",
#     #                             "profile_photo_url": "https://ui-avatars.com/api/?name=Test&color=7F9CF5&background=EBF4FF"
#     #                         }
#     #                     ],
#     #                     "pagination": {
#     #                         "current_page": page,
#     #                         "per_page": per_page,
#     #                         "total": 1,
#     #                         "total_pages": 1
#     #                     }
#     #                 }
#     #         elif response.status_code == 401:
#     #             # Token expired or invalid - clear authentication
#     #             self.write({
#     #                 'auth_response': False,
#     #                 'last_successful_auth': False,
#     #                 'api_token': False,
#     #             })
#     #             raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
#     #         else:
#     #             _logger.error(f"API Error: {response.status_code} - {response.text}")
#     #             raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

#     #     except requests.exceptions.RequestException as e:
#     #         _logger.error(f"API Request failed: {e}")
#     #         raise UserError(_('Failed to connect to API: %s') % str(e))

#     def get_loyalty_customers(self, page=1, per_page=10, start_date=None, end_date=None):
#         """Get loyalty customers from API with date range and pagination using POST method"""
#         if not self.api_token:
#             raise UserError(_('No API token configured. Please authenticate first.'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             # Prepare payload exactly like your working Postman request
#             payload = {
#                 "page": page,
#                 "per_page": per_page
#             }

#             # Add date range if provided
#             if start_date:
#                 payload["start_date"] = start_date
#             if end_date:
#                 payload["end_date"] = end_date

#             _logger.info(f"Making POST request to loyalty customers API with payload: {payload}")
#             _logger.info(f"Headers: {headers}")
            
#             # Use POST method as confirmed working in Postman
#             response = requests.post(
#                 'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             _logger.info(f"POST API Response Status: {response.status_code}")
#             _logger.info(f"POST API Response Text: {response.text}")

#             if response.status_code == 200:
#                 try:
#                     response_data = response.json()
#                     _logger.info(f"Successfully parsed JSON response: {response_data}")
                    
#                     # Handle the API response structure - FIXED PAGINATION LOGIC
#                     if response_data.get('status') == 1:
#                         customers = response_data.get('data', [])
                        
#                         # Extract actual pagination info from API response
#                         # Common API pagination response structures
#                         pagination_info = response_data.get('pagination', {})
#                         meta_info = response_data.get('meta', {})
                        
#                         # Try to get total count from various possible locations
#                         total_customers = (
#                             pagination_info.get('total') or 
#                             meta_info.get('total') or 
#                             response_data.get('total') or 
#                             response_data.get('total_count') or
#                             len(customers)  # fallback
#                         )
                        
#                         # Calculate total pages properly
#                         total_pages = max(1, (total_customers + per_page - 1) // per_page)
                        
#                         # Get current page info
#                         current_page = (
#                             pagination_info.get('current_page') or
#                             meta_info.get('current_page') or
#                             response_data.get('current_page') or
#                             page
#                         )
                        
#                         return {
#                             "customers": customers,
#                             "pagination": {
#                                 "current_page": current_page,
#                                 "per_page": per_page,
#                                 "total": total_customers,
#                                 "total_pages": total_pages,
#                                 "has_next": current_page < total_pages,
#                                 "has_previous": current_page > 1
#                             }
#                         }
#                     else:
#                         _logger.warning(f"API returned error status: {response_data}")
#                         return {
#                             "customers": [],
#                             "pagination": {
#                                 "current_page": page,
#                                 "per_page": per_page,
#                                 "total": 0,
#                                 "total_pages": 1,
#                                 "has_next": False,
#                                 "has_previous": False
#                             }
#                         }
                        
#                 except json.JSONDecodeError as json_error:
#                     _logger.warning(f"API returned non-JSON response: {json_error}")
#                     # If response is not JSON, return a mock structure
#                     return {
#                         "customers": [
#                             {
#                                 "id": 1,
#                                 "name": "API Connection Successful - Non-JSON Response",
#                                 "lname": "",
#                                 "email": "test@example.com", 
#                                 "phone": "1234567890",
#                                 "created_at": "2024-09-25 12:00:00",
#                                 "profile_photo_url": "https://ui-avatars.com/api/?name=Test&color=7F9CF5&background=EBF4FF"
#                             }
#                         ],
#                         "pagination": {
#                             "current_page": page,
#                             "per_page": per_page,
#                             "total": 1,
#                             "total_pages": 1,
#                             "has_next": False,
#                             "has_previous": False
#                         }
#                     }
#             elif response.status_code == 401:
#                 # Token expired or invalid - clear authentication
#                 self.write({
#                     'auth_response': False,
#                     'last_successful_auth': False,
#                     'api_token': False,
#                 })
#                 raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
#             else:
#                 _logger.error(f"API Error: {response.status_code} - {response.text}")
#                 raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to API: %s') % str(e))






############################ without custom pagination #############################################


# class PosApiIntegrationSettings(models.Model):
#     """Model to store POS API Integration settings"""
#     _name = 'pos.api.integration.settings'
#     _description = 'POS API Integration Settings'
#     _rec_name = 'name'

#     name = fields.Char(
#         'Name', default='POS API Integration Settings', required=True)
#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Char('POS/Store Name', required=True)
#     auth_response = fields.Text('Authentication Response')
#     last_auth_attempt = fields.Datetime('Last Authentication Attempt')
#     last_successful_auth = fields.Datetime('Last Successful Authentication')
#     api_token = fields.Char('API Token')  # Store the API token

#     # Add a computed field to show authentication status
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', compute='_compute_auth_status', store=True)

#     @api.depends('api_token', 'last_successful_auth')
#     def _compute_auth_status(self):
#         """Compute authentication status based on token and timestamp"""
#         for record in self:
#             # Check if we have both a token and a recent successful authentication
#             if record.api_token and record.last_successful_auth:
#                 record.auth_status = 'authenticated'
#             else:
#                 record.auth_status = 'not_authenticated'

#     @api.model
#     def create(self, vals):
#         """Ensure only one record exists"""
#         existing = self.search([])
#         if existing:
#             existing.write(vals)
#             return existing
#         return super(PosApiIntegrationSettings, self).create(vals)

#     @api.model
#     def get_current_authentication(self):
#         """Get current authentication details"""
#         setting = self.search([], limit=1)
#         if setting and setting.auth_status == 'authenticated':
#             return {
#                 'company_name': setting.company_name,
#                 'branch_name': setting.branch_name,
#                 'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
#                 'last_successful_auth': setting.last_successful_auth,
#                 'is_authenticated': True,
#                 'api_token': setting.api_token
#             }
#         return {'is_authenticated': False}

#     @api.model
#     def is_authenticated_status(self):
#         """Check if currently authenticated"""
#         setting = self.search([], limit=1)
#         return setting.auth_status == 'authenticated' if setting else False

#     @api.model
#     def open_pos_api_smart(self):
#         """Smart method to open authentication form or redirect to customer list"""
#         _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

#         # Check if authenticated
#         is_auth = self.is_authenticated_status()
#         _logger.info(f"Is authenticated: {is_auth}")

#         if not is_auth:
#             _logger.info("=== OPENING AUTHENTICATION FORM ===")
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': 'POS API Authentication',
#                 'res_model': 'pos.api.authentication',
#                 'view_mode': 'form',
#                 'target': 'new',
#             }
#         else:
#             _logger.info("=== REDIRECTING TO CUSTOMER LIST ===")
#             # Get customer list and redirect to it
#             customer_obj = self.env['pos.api.customer.list']
#             return customer_obj.get_customer_list_action()

#     def get_loyalty_customers(self, start_date=None, end_date=None):
#         """Get ALL loyalty customers from API - simplified version without pagination"""
#         if not self.api_token:
#             raise UserError(_('No API token configured. Please authenticate first.'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             # Simple payload - get all data
#             payload = {}

#             # Add date range if provided
#             if start_date:
#                 payload["start_date"] = start_date
#             if end_date:
#                 payload["end_date"] = end_date
#             if start_date and end_date:
#                         with open("D:/pos_api_odoo/odoo-18/api_addons/odoo_django_integration/models/date.txt","a") as f:
#                             f.write(f"start_date:{payload.get('start_date', 'N/A')}, end date:{payload.get('end_date', 'N/A')}\n")

#             _logger.info(f"Making POST request to loyalty customers API with payload: {payload}")
#             _logger.info(f"Headers: {headers}")

            
            
#             # Use POST method
#             response = requests.post(
#                 'https://stagingadminpos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=30  # Increased timeout for larger datasets
#             )

#             _logger.info(f"API Response Status: {response.status_code}")
#             _logger.info(f"API Response Text: {response.text}")

#             if response.status_code == 200:
#                 try:
#                     response_data = response.json()
#                     _logger.info(f"Successfully parsed JSON response")
                    
#                     if response_data.get('status') == 1:
#                         customers = response_data.get('data', [])
#                         _logger.info(f"Retrieved {len(customers)} customers from API")
#                         return customers
#                     else:
#                         _logger.warning(f"API returned error status: {response_data}")
#                         return []
                        
#                 except json.JSONDecodeError as json_error:
#                     _logger.warning(f"API returned non-JSON response: {json_error}")
#                     # Return mock data for testing if API doesn't return proper JSON
#                     return [
#                         {
#                             "id": 1,
#                             "name": "API Connection Successful - Non-JSON Response",
#                             "lname": "",
#                             "email": "test@example.com", 
#                             "phone": "1234567890",
#                             "created_at": "2024-09-25 12:00:00",
#                             "profile_photo_url": "https://ui-avatars.com/api/?name=Test&color=7F9CF5&background=EBF4FF"
#                         }
#                     ]
                    
#             elif response.status_code == 401:
#                 # Token expired or invalid - clear authentication
#                 self.write({
#                     'auth_response': False,
#                     'last_successful_auth': False,
#                     'api_token': False,
#                 })
#                 raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
#             else:
#                 _logger.error(f"API Error: {response.status_code} - {response.text}")
#                 raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to API: %s') % str(e))
############################################   temp #############################################################

class PosApiIntegrationSettings(models.Model):
    """Model to store POS API Integration settings"""
    _name = 'pos.api.integration.settings'
    _description = 'POS API Integration Settings'
    _rec_name = 'name'

    name = fields.Char(
        'Name', default='POS API Integration Settings', required=True)
    company_name = fields.Char('Company Name', required=True)
    branch_name = fields.Char('POS/Store Name', required=True)
    auth_response = fields.Text('Authentication Response')
    last_auth_attempt = fields.Datetime('Last Authentication Attempt')
    last_successful_auth = fields.Datetime('Last Successful Authentication')
    api_token = fields.Char('API Token')

    auth_status = fields.Selection([
        ('authenticated', 'Authenticated'),
        ('not_authenticated', 'Not Authenticated')
    ], string='Authentication Status', compute='_compute_auth_status', store=True)

    @api.depends('api_token', 'last_successful_auth')
    def _compute_auth_status(self):
        """Compute authentication status based on token and timestamp"""
        for record in self:
            if record.api_token and record.last_successful_auth:
                record.auth_status = 'authenticated'
            else:
                record.auth_status = 'not_authenticated'

    @api.model
    def create(self, vals):
        """Ensure only one record exists"""
        existing = self.search([])
        if existing:
            existing.write(vals)
            return existing
        return super(PosApiIntegrationSettings, self).create(vals)

    @api.model
    def get_current_authentication(self):
        """Get current authentication details"""
        setting = self.search([], limit=1)
        if setting and setting.auth_status == 'authenticated':
            return {
                'company_name': setting.company_name,
                'branch_name': setting.branch_name,
                'auth_response': json.loads(setting.auth_response) if setting.auth_response else {},
                'last_successful_auth': setting.last_successful_auth,
                'is_authenticated': True,
                'api_token': setting.api_token
            }
        return {'is_authenticated': False}

    @api.model
    def is_authenticated_status(self):
        """Check if currently authenticated"""
        setting = self.search([], limit=1)
        return setting.auth_status == 'authenticated' if setting else False

    @api.model
    def open_pos_api_smart(self):
        """Smart method to open authentication form or redirect to customer list"""
        _logger.info("=== CHECKING POS API AUTHENTICATION STATUS ===")

        is_auth = self.is_authenticated_status()
        _logger.info(f"Is authenticated: {is_auth}")

        if not is_auth:
            _logger.info("=== OPENING AUTHENTICATION FORM ===")
            return {
                'type': 'ir.actions.act_window',
                'name': 'POS API Authentication',
                'res_model': 'pos.api.authentication',
                'view_mode': 'form',
                'target': 'new',
            }
        else:
            _logger.info("=== REDIRECTING TO CUSTOMER LIST ===")
            customer_obj = self.env['pos.api.customer.list']
            return customer_obj.get_customer_list_action()

    def get_loyalty_customers(self, start_date=None, end_date=None, page=1, per_page=100):
        """Get loyalty customers from API with pagination using POST method"""
        if not self.api_token:
            raise UserError(_('No API token configured. Please authenticate first.'))

        try:
            headers = {
                'Content-Type': 'application/json',
                'connected-app-api': self.api_token
            }

            # Build payload with pagination
            payload = {
                "page": page,
                "per_page": per_page
            }

            # Add date range if provided
            if start_date:
                payload["start_date"] = start_date
            if end_date:
                payload["end_date"] = end_date

            _logger.info(f"Making POST request to loyalty customers API - Page {page}")
            _logger.info(f"Payload: {payload}")
            
            response = requests.post(
                'https://spos.limerr.co/api/connected-apps/v1/loyalty-customers-list',
                headers=headers,
                data=json.dumps(payload),
                timeout=30
            )

            _logger.info(f"API Response Status: {response.status_code}")

            if response.status_code == 200:
                try:
                    response_data = response.json()
                    _logger.info(f"Successfully parsed JSON response")
                    _logger.info(f"Response data type: {type(response_data)}")
                    _logger.info(f"Response data: {response_data}")
                    
                    if response_data.get('status') == 1:
                        data = response_data.get('data', {})
                        
                        # Handle both list and dict responses
                        if isinstance(data, list):
                            # API returns a simple list without pagination
                            _logger.info(f"API returned list format with {len(data)} customers")
                            return {
                                'customers': data,
                                'total': len(data),
                                'current_page': page,
                                'last_page': page,  # Only one page if list format
                                'per_page': per_page
                            }
                        elif isinstance(data, dict):
                            # API returns paginated dict format
                            customers = data.get('data', [])
                            total = data.get('total', 0)
                            current_page = data.get('current_page', 1)
                            last_page = data.get('last_page', 1)
                            if start_date and end_date:
                                with open("D:/pos_api_odoo/odoo-18/api_addons/odoo_django_integration/models/date.txt","a") as f:
                                    f.write(f"start_date:{payload.get('start_date', 'N/A')}, end date:{payload.get('end_date', 'N/A')}\n")
                                                            
                            _logger.info(f"Retrieved {len(customers)} customers from page {current_page} of {last_page}")
                            _logger.info(f"Total customers: {total}")
                            
                            return {
                                'customers': customers,
                                'total': total,
                                'current_page': current_page,
                                'last_page': last_page,
                                'per_page': per_page
                            }
                        else:
                            _logger.warning(f"Unexpected data format: {type(data)}")
                            return {
                                'customers': [],
                                'total': 0,
                                'current_page': 1,
                                'last_page': 1,
                                'per_page': per_page
                            }
                    else:
                        _logger.warning(f"API returned error status: {response_data}")
                        return {
                            'customers': [],
                            'total': 0,
                            'current_page': 1,
                            'last_page': 1,
                            'per_page': per_page
                        }
                        
                except json.JSONDecodeError as json_error:
                    _logger.warning(f"API returned non-JSON response: {json_error}")
                    return {
                        'customers': [],
                        'total': 0,
                        'current_page': 1,
                        'last_page': 1,
                        'per_page': per_page
                    }
                    
            elif response.status_code == 401:
                self.write({
                    'auth_response': False,
                    'last_successful_auth': False,
                    'api_token': False,
                })
                raise UserError(_('Authentication token expired or invalid. Please re-authenticate.'))
            else:
                _logger.error(f"API Error: {response.status_code} - {response.text}")
                raise UserError(_('Failed to fetch customer data: %s - %s') % (response.status_code, response.text))

        except requests.exceptions.RequestException as e:
            _logger.error(f"API Request failed: {e}")
            raise UserError(_('Failed to connect to API: %s') % str(e))









########################################################################################################


# class PosApiAuthentication(models.TransientModel):
#     _name = 'pos.api.authentication'
#     _description = 'POS API Authentication Form'

#     company_name = fields.Char(
#         'Company Name', required=True, help='Enter your company name')
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True,
#         help='Select your POS/store name'
#     )
#     api_token = fields.Char(
#         'API Token',
#         required=True,
#         help='Enter your API token for authentication'
#     )
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Auto-populate company and POS information"""
#         res = super(PosApiAuthentication, self).default_get(fields)
#         res['company_name'] = self.env.company.name
#         branch_name = self._get_current_pos_name()
#         if branch_name:
#             res['branch_name'] = branch_name
#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (branch name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return False

#     def test_api_connection(self):
#         """Test API connection without authentication"""
#         if not self.api_url:
#             raise UserError(_('Please provide API URL'))

#         try:
#             # Just test if the API endpoint is reachable
#             response = requests.get(
#                 self.api_url.replace('/authenticate-app', '/health-check'),
#                 timeout=5
#             )

#             # 404 is ok, means server is up
#             if response.status_code in [200, 404]:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server is reachable. You can proceed with authentication.'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server returned status: %s') % response.status_code,
#                         'type': 'warning',
#                         'sticky': False,
#                     }
#                 }

#         except requests.exceptions.RequestException as e:
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'display_notification',
#                 'params': {
#                     'title': _('Connection Failed'),
#                     'message': _('Cannot reach API server: %s') % str(e),
#                     'type': 'danger',
#                     'sticky': True,
#                 }
#             }

#     def authenticate_pos_api(self):
#         """Authenticate with Limerr POS API and redirect to customer list"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             _logger.info(f"Authenticating with payload: {payload}")

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             _logger.info(f"Authentication response: {response.status_code} - {response.text}")

#             if response.status_code == 200:
#                 response_data = response.json()
                
#                 # Store successful authentication response
#                 self._store_authentication_response(response_data)

#                 # Redirect to the loyalty customers list
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action()
                
#             elif response.status_code == 401:
#                 raise UserError(
#                     _('Authentication failed: Invalid API token or credentials'))
#             elif response.status_code == 400:
#                 raise UserError(
#                     _('Bad Request: Please check your company name and branch name'))
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def _store_authentication_response(self, response_data):
#         """Store successful authentication response"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })


################################### without pagination ####################################

# class PosApiAuthentication(models.TransientModel):
#     _name = 'pos.api.authentication'
#     _description = 'POS API Authentication Form'

#     company_name = fields.Char(
#         'Company Name', required=True, help='Enter your company name')
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True,
#         help='Select your POS/store name'
#     )
#     api_token = fields.Char(
#         'API Token',
#         required=True,
#         help='Enter your API token for authentication'
#     )
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Auto-populate company and POS information"""
#         res = super(PosApiAuthentication, self).default_get(fields)
#         res['company_name'] = self.env.company.name
#         branch_name = self._get_current_pos_name()
#         if branch_name:
#             res['branch_name'] = branch_name
#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (branch name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return False

#     def test_api_connection(self):
#         """Test API connection without authentication"""
#         if not self.api_url:
#             raise UserError(_('Please provide API URL'))

#         try:
#             # Just test if the API endpoint is reachable
#             response = requests.get(
#                 self.api_url.replace('/authenticate-app', '/health-check'),
#                 timeout=5
#             )

#             # 404 is ok, means server is up
#             if response.status_code in [200, 404]:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server is reachable. You can proceed with authentication.'),
#                         'type': 'success',
#                         'sticky': False,
#                     }
#                 }
#             else:
#                 return {
#                     'type': 'ir.actions.client',
#                     'tag': 'display_notification',
#                     'params': {
#                         'title': _('Connection Test'),
#                         'message': _('API server returned status: %s') % response.status_code,
#                         'type': 'warning',
#                         'sticky': False,
#                     }
#                 }

#         except requests.exceptions.RequestException as e:
#             return {
#                 'type': 'ir.actions.client',
#                 'tag': 'display_notification',
#                 'params': {
#                     'title': _('Connection Failed'),
#                     'message': _('Cannot reach API server: %s') % str(e),
#                     'type': 'danger',
#                     'sticky': True,
#                 }
#             }

#     def authenticate_pos_api(self):
#         """Authenticate with Limerr POS API and redirect to customer list"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             _logger.info(f"Authenticating with payload: {payload}")

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             _logger.info(f"Authentication response: {response.status_code} - {response.text}")

#             if response.status_code == 200:
#                 response_data = response.json()
                
#                 # Store successful authentication response
#                 self._store_authentication_response(response_data)

#                 # Redirect to the loyalty customers list
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action()
                
#             elif response.status_code == 401:
#                 raise UserError(
#                     _('Authentication failed: Invalid API token or credentials'))
#             elif response.status_code == 400:
#                 raise UserError(
#                     _('Bad Request: Please check your company name and branch name'))
#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def _store_authentication_response(self, response_data):
#         """Store successful authentication response"""
#         settings_obj = self.env['pos.api.integration.settings']
#         existing_setting = settings_obj.search([], limit=1)

#         if existing_setting:
#             existing_setting.write({
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })
#         else:
#             settings_obj.create({
#                 'name': 'POS API Settings',
#                 'company_name': self.company_name,
#                 'branch_name': self.branch_name,
#                 'auth_response': json.dumps(response_data),
#                 'last_successful_auth': fields.Datetime.now(),
#                 'last_auth_attempt': fields.Datetime.now(),
#                 'api_token': self.api_token,
#             })
#################################### temp #############################################

class PosApiAuthentication(models.TransientModel):
    _name = 'pos.api.authentication'
    _description = 'POS API Authentication Form'

    company_name = fields.Char(
        'Company Name', required=True, help='Enter your company name')
    branch_name = fields.Selection(
        selection='_get_pos_configs',
        string='POS/Store Name',
        required=True,
        help='Select your POS/store name'
    )
    api_token = fields.Char(
        'API Token',
        required=True,
        help='Enter your API token for authentication'
    )
    api_url = fields.Char(
        'API URL',
        default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
        help='Limerr POS API Authentication URL'
    )

    @api.model
    def _get_pos_configs(self):
        """Get available POS configurations as selection options"""
        pos_configs = self.env['pos.config'].search([('active', '=', True)])
        return [(config.name, config.name) for config in pos_configs]

    @api.model
    def default_get(self, fields):
        """Auto-populate company and POS information"""
        res = super(PosApiAuthentication, self).default_get(fields)
        res['company_name'] = self.env.company.name
        branch_name = self._get_current_pos_name()
        if branch_name:
            res['branch_name'] = branch_name
        return res

    def _get_current_pos_name(self):
        """Get current POS name (branch name) from session or config"""
        pos_session = self.env['pos.session'].search([
            ('state', '=', 'opened'),
            ('user_id', '=', self.env.user.id)
        ], limit=1)

        if pos_session:
            return pos_session.config_id.name

        pos_config = self.env['pos.config'].search([
            ('active', '=', True)
        ], limit=1)

        if pos_config:
            return pos_config.name

        return False

    def authenticate_pos_api(self):
        """Authenticate with Limerr POS API and redirect to customer list"""
        if not self.company_name or not self.branch_name or not self.api_token:
            raise UserError(
                _('Please enter company name, select POS/store name, and provide API token'))

        try:
            headers = {
                'Content-Type': 'application/json',
                'connected-app-api': self.api_token
            }

            payload = {
                "app_details": {
                    "company_name": self.company_name,
                    "branch_name": self.branch_name
                }
            }

            _logger.info(f"Authenticating with payload: {payload}")

            response = requests.post(
                self.api_url,
                headers=headers,
                data=json.dumps(payload),
                timeout=10
            )

            _logger.info(f"Authentication response: {response.status_code}")

            if response.status_code == 200:
                response_data = response.json()
                self._store_authentication_response(response_data)
                customer_obj = self.env['pos.api.customer.list']
                return customer_obj.get_customer_list_action()
                
            elif response.status_code == 401:
                raise UserError(
                    _('Authentication failed: Invalid API token or credentials'))
            elif response.status_code == 400:
                raise UserError(
                    _('Bad Request: Please check your company name and branch name'))
            else:
                raise UserError(_('API Error: %s - %s') %
                                (response.status_code, response.text))

        except requests.exceptions.RequestException as e:
            _logger.error(f"API Request failed: {e}")
            raise UserError(_('Failed to connect to POS API: %s') % str(e))

    def _store_authentication_response(self, response_data):
        """Store successful authentication response"""
        settings_obj = self.env['pos.api.integration.settings']
        existing_setting = settings_obj.search([], limit=1)

        if existing_setting:
            existing_setting.write({
                'company_name': self.company_name,
                'branch_name': self.branch_name,
                'auth_response': json.dumps(response_data),
                'last_successful_auth': fields.Datetime.now(),
                'last_auth_attempt': fields.Datetime.now(),
                'api_token': self.api_token,
            })
        else:
            settings_obj.create({
                'name': 'POS API Settings',
                'company_name': self.company_name,
                'branch_name': self.branch_name,
                'auth_response': json.dumps(response_data),
                'last_successful_auth': fields.Datetime.now(),
                'last_auth_attempt': fields.Datetime.now(),
                'api_token': self.api_token,
            })


#####################################################################################


# class PosApiCustomerList(models.TransientModel):
#     _name = 'pos.api.customer.list'
#     _description = 'POS API Customer List'

#     # Updated fields to match API response
#     customer_id = fields.Integer('Customer ID', readonly=True)
#     name = fields.Char('First Name', readonly=True)
#     lname = fields.Char('Last Name', readonly=True)
#     full_name = fields.Char('Full Name', compute='_compute_full_name', readonly=True)
#     email = fields.Char('Email', readonly=True)
#     phone = fields.Char('Phone', readonly=True)
#     created_at = fields.Datetime('Created Date', readonly=True)
#     profile_photo_url = fields.Char('Profile Photo URL', readonly=True)
    
#     # Add date range fields for filtering in the customer list itself
#     start_date = fields.Date('Start Date')
#     end_date = fields.Date('End Date')

#     current_page_info = fields.Char('Current Page', readonly=True)
#     total_pages_info = fields.Char('Total Pages', readonly=True)
#     total_records_info = fields.Char('Total Records', readonly=True)
#     pagination_summary = fields.Char('Pagination Summary', readonly=True)

    
#     @api.model
#     def search(self, args, offset=0, limit=None, order=None, count=False):
#         """Override search to implement API-based pagination"""
        
#         # If just counting, return the total from API
#         if count:
#             settings_obj = self.env['pos.api.integration.settings']
#             setting = settings_obj.search([], limit=1)
#             if setting and setting.api_token:
#                 try:
#                     # Get first page to get total count
#                     customers_data = setting.get_loyalty_customers(page=1, per_page=1)
#                     return customers_data.get('pagination', {}).get('total', 0)
#                 except:
#                     return 0
#             return 0

#         # Calculate page from offset and limit
#         page = (offset // (limit or 10)) + 1 if limit else 1
#         per_page = limit or 10

#         # Get context for date filters
#         context = self.env.context
#         start_date = context.get('start_date')
#         end_date = context.get('end_date')

#         # Fetch data from API
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)
        
#         if not setting or not setting.api_token:
#             return super().search(args, offset=offset, limit=limit, order=order, count=count)

#         try:
#             customers_data = setting.get_loyalty_customers(
#                 page=page,
#                 per_page=per_page,
#                 start_date=start_date,
#                 end_date=end_date
#             )

#             # Clear existing records
#             existing_customers = super().search([])
#             existing_customers.unlink()

#             # Create new records from API data
#             customers_list = customers_data.get('customers', [])
#             created_records = self.env['pos.api.customer.list']
            
#             for customer in customers_list:
#                 created_at = False
#                 if customer.get('created_at'):
#                     try:
#                         created_at = datetime.strptime(customer.get('created_at'), '%Y-%m-%d %H:%M:%S')
#                     except ValueError:
#                         pass

#                 record = self.create({
#                     'customer_id': customer.get('id', 0),
#                     'name': customer.get('name', ''),
#                     'lname': customer.get('lname', ''),
#                     'email': customer.get('email', ''),
#                     'phone': customer.get('phone', ''),
#                     'created_at': created_at,
#                     'profile_photo_url': customer.get('profile_photo_url', ''),
#                 })
#                 created_records += record

#             return created_records

#         except Exception as e:
#             _logger.error(f"Error in search override: {e}")
#             return super().search(args, offset=offset, limit=limit, order=order, count=count)

#     @api.model
#     def get_customer_list_action_with_pagination(self, start_date=None, end_date=None):
#         """Get customer list action with built-in Odoo pagination"""
        
#         # Store filter context for the search method
#         context = {
#             'create': False, 
#             'edit': False, 
#             'delete': False,
#             'start_date': start_date,
#             'end_date': end_date,
#         }

#         # Create window title
#         title_parts = ['Loyalty Customers']
#         if start_date and end_date:
#             title_parts.append(f'{start_date} to {end_date}')
#         elif start_date:
#             title_parts.append(f'from {start_date}')
#         elif end_date:
#             title_parts.append(f'until {end_date}')
#         else:
#             title_parts.append('All Records')
            
#         window_title = ' - '.join(title_parts)

#         return {
#             'type': 'ir.actions.act_window',
#             'name': window_title,
#             'res_model': 'pos.api.customer.list',
#             'view_mode': 'list,form',
#             'target': 'current',
#             'context': context,
#             'domain': [],
#         }
    
#     def refresh_customers(self):
#         """Refresh the customer list with current filters"""
#         # Get current context for pagination and filters
#         context = self.env.context
#         current_page = context.get('current_page', 1)
#         per_page = context.get('per_page', 10)
#         start_date = context.get('start_date')
#         end_date = context.get('end_date')
        
#         # Call the existing get_customer_list_action method
#         return self.get_customer_list_action(
#             page=current_page,
#             per_page=per_page,
#             start_date=start_date,
#             end_date=end_date
#         )
    
#     @api.depends('name', 'lname')
#     def _compute_full_name(self):
#         """Compute full name from first name and last name"""
#         for record in self:
#             names = []
#             if record.name:
#                 names.append(record.name)
#             if record.lname and record.lname.strip():
#                 names.append(record.lname.strip())
#             record.full_name = ' '.join(names)
    
#     def apply_date_filter(self):
#         """Apply date filter from header fields and refresh customer list"""
#         # This method uses the start_date and end_date fields from the current record
#         # to apply filtering
#         if self.start_date and self.end_date and self.start_date > self.end_date:
#             raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#         return self.get_customer_list_action(
#             page=1,
#             per_page=10,
#             start_date=self.start_date.strftime('%Y-%m-%d') if self.start_date else None,
#             end_date=self.end_date.strftime('%Y-%m-%d') if self.end_date else None
#         )
    
#     # def refresh_customers(self):
#     #     """Refresh the current customer list with same filters"""
#     #     # Get current context to maintain filters
#     #     context = self.env.context
#     #     page = context.get('current_page', 1)
#     #     per_page = context.get('per_page', 10)
#     #     start_date = context.get('start_date')
#     #     end_date = context.get('end_date')
        
#     #     return self.get_customer_list_action(
#     #         page=page,
#     #         per_page=per_page,
#     #         start_date=start_date,
#     #         end_date=end_date
#     #     )

#     def open_date_range_filter(self):
#         """Open date range filter form"""
#         return {
#             'type': 'ir.actions.act_window',
#             'name': 'Set Date Range for Customer Data',
#             'res_model': 'pos.api.customer.list.filter',
#             'view_mode': 'form',
#             'target': 'new',
#         }
#     # def get_all_customers(self):
#     #     """Fetch ALL customers by making multiple API calls if needed"""
#     #     context = self.env.context
#     #     start_date = context.get('start_date')
#     #     end_date = context.get('end_date')
        
#     #     # First, get the first page to determine total count
#     #     first_page_data = self.get_customer_list_action(
#     #         page=1, 
#     #         per_page=100,  # Use larger per_page to minimize API calls
#     #         start_date=start_date, 
#     #         end_date=end_date
#     #     )
        
#     #     # Check if we have all data or need to fetch more
#     #     context = self.env.context
#     #     total_records = context.get('total_records', 0)
        
#     #     if total_records > 100:
#     #         # Need to fetch remaining pages
#     #         total_pages = context.get('total_pages', 1)
            
#     #         # Fetch remaining pages
#     #         for page in range(2, total_pages + 1):
#     #             self.get_customer_list_action(
#     #                 page=page,
#     #                 per_page=100,
#     #                 start_date=start_date,
#     #                 end_date=end_date
#     #             )
        
#     #     return {
#     #         'type': 'ir.actions.client',
#     #         'tag': 'display_notification',
#     #         'params': {
#     #             'title': _('All Data Loaded'),
#     #             'message': _('Successfully loaded all %s customer records.') % total_records,
#     #             'type': 'success',
#     #             'sticky': False,
#     #         }
#     #     }
    



#     #######################################################################
    
#     # @api.model
#     # def get_customer_list_action(self, page=1, per_page=10, start_date=None, end_date=None):
#     #     """Get customer list from API and display without default date range"""
#     #     settings_obj = self.env['pos.api.integration.settings']
#     #     setting = settings_obj.search([], limit=1)
        
#     #     if not setting or not setting.api_token:
#     #         raise UserError(_('Not authenticated. Please authenticate first.'))

#     #     try:
#     #         # Remove default date range - only use provided dates
#     #         customers_data = setting.get_loyalty_customers(
#     #             page=page,
#     #             per_page=per_page,
#     #             start_date=start_date,
#     #             end_date=end_date
#     #         )
            
#     #         # Clear existing records for this session
#     #         existing_customers = self.search([])
#     #         existing_customers.unlink()
            
#     #         # Get pagination info
#     #         pagination = customers_data.get('pagination', {})
#     #         total_records = pagination.get('total', 0)
#     #         total_pages = pagination.get('total_pages', 1)
#     #         current_page = pagination.get('current_page', page)
            
#     #         # Create customer records from API data
#     #         customers_list = customers_data.get('customers', [])
#     #         if customers_list:
#     #             for customer in customers_list:
#     #                 # Parse created_at datetime
#     #                 created_at = False
#     #                 if customer.get('created_at'):
#     #                     try:
#     #                         created_at = datetime.strptime(customer.get('created_at'), '%Y-%m-%d %H:%M:%S')
#     #                     except ValueError:
#     #                         _logger.warning(f"Could not parse created_at: {customer.get('created_at')}")
                    
#     #                 self.create({
#     #                     'customer_id': customer.get('id', 0),
#     #                     'name': customer.get('name', ''),
#     #                     'lname': customer.get('lname', ''),
#     #                     'email': customer.get('email', ''),
#     #                     'phone': customer.get('phone', ''),
#     #                     'created_at': created_at,
#     #                     'profile_photo_url': customer.get('profile_photo_url', ''),
#     #                 })
#     #         else:
#     #             # Create a message record when no customers found
#     #             date_range_text = ""
#     #             if start_date and end_date:
#     #                 date_range_text = f" for date range: {start_date} to {end_date}"
#     #             elif start_date:
#     #                 date_range_text = f" from date: {start_date}"
#     #             elif end_date:
#     #                 date_range_text = f" until date: {end_date}"
#     #             else:
#     #                 date_range_text = " (no date filter applied)"
                    
#     #             self.create({
#     #                 'customer_id': 0,
#     #                 'name': f'No customers found{date_range_text}',
#     #                 'lname': '',
#     #                 'email': '',
#     #                 'phone': '',
#     #                 'created_at': fields.Datetime.now(),
#     #                 'profile_photo_url': '',
#     #             })
            
#     #         # Create window title based on date range
#     #         title_parts = [f'Loyalty Customers (Page {current_page} of {total_pages})']
#     #         if start_date and end_date:
#     #             title_parts.append(f'{start_date} to {end_date}')
#     #         elif start_date:
#     #             title_parts.append(f'from {start_date}')
#     #         elif end_date:
#     #             title_parts.append(f'until {end_date}')
#     #         else:
#     #             title_parts.append('All Records')
                
#     #         window_title = ' - '.join(title_parts)
            
#     #         # Store the current filters in context for the view
#     #         context = {
#     #             'create': False, 
#     #             'edit': False, 
#     #             'delete': False,
#     #             'current_page': current_page,
#     #             'total_pages': total_pages,
#     #             'total_records': total_records,
#     #             'start_date': start_date,
#     #             'end_date': end_date,
#     #             'per_page': per_page,
#     #         }
            
#     #         return {
#     #             'type': 'ir.actions.act_window',
#     #             'name': window_title,
#     #             'res_model': 'pos.api.customer.list',
#     #             'view_mode': 'list,form',
#     #             'target': 'current',
#     #             'context': context,
#     #             'domain': [],
#     #         }
            
#     #     except Exception as e:
#     #         _logger.error(f"Failed to fetch customer data: {e}")
#     #         # Check if it's an authentication error
#     #         if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
#     #             # Clear the authentication status
#     #             if setting:
#     #                 setting.write({
#     #                     'auth_response': False,
#     #                     'last_successful_auth': False,
#     #                     'api_token': False,
#     #                 })
#     #             # Redirect to authentication instead of showing error
#     #             return {
#     #                 'type': 'ir.actions.act_window',
#     #                 'name': 'POS API Authentication',
#     #                 'res_model': 'pos.api.authentication',
#     #                 'view_mode': 'form',
#     #                 'target': 'new',
#     #             }
#     #         raise UserError(_('Failed to fetch customer data: %s') % str(e))

#     @api.model
#     def get_customer_list_action(self, page=1, per_page=10, start_date=None, end_date=None):
#         """Get customer list from API and display with proper pagination"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)
        
#         if not setting or not setting.api_token:
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         try:
#             # Get customers data from API
#             customers_data = setting.get_loyalty_customers(
#                 page=page,
#                 per_page=per_page,
#                 start_date=start_date,
#                 end_date=end_date
#             )
            
#             # Clear existing records for this session
#             existing_customers = self.search([])
#             existing_customers.unlink()
            
#             # Get pagination info
#             pagination = customers_data.get('pagination', {})
#             total_records = pagination.get('total', 0)
#             total_pages = pagination.get('total_pages', 1)
#             current_page = pagination.get('current_page', page)
#             has_next = pagination.get('has_next', False)
#             has_previous = pagination.get('has_previous', False)
            
#             # Create customer records from API data
#             customers_list = customers_data.get('customers', [])
#             if customers_list:
#                 for customer in customers_list:
#                     # Parse created_at datetime
#                     created_at = False
#                     if customer.get('created_at'):
#                         try:
#                             created_at = datetime.strptime(customer.get('created_at'), '%Y-%m-%d %H:%M:%S')
#                         except ValueError:
#                             _logger.warning(f"Could not parse created_at: {customer.get('created_at')}")
                    
#                     # CREATE RECORDS WITH PAGINATION INFO
#                     self.create({
#                         'customer_id': customer.get('id', 0),
#                         'name': customer.get('name', ''),
#                         'lname': customer.get('lname', ''),
#                         'email': customer.get('email', ''),
#                         'phone': customer.get('phone', ''),
#                         'created_at': created_at,
#                         'profile_photo_url': customer.get('profile_photo_url', ''),
#                         # Add pagination info to each record
#                         'current_page_info': str(current_page),
#                         'total_pages_info': str(total_pages),
#                         'total_records_info': str(total_records),
#                         'pagination_summary': f"Page {current_page} of {total_pages} ({total_records} total)",
#                     })
#             else:
#                 # Create a message record when no customers found
#                 date_range_text = ""
#                 if start_date and end_date:
#                     date_range_text = f" for date range: {start_date} to {end_date}"
#                 elif start_date:
#                     date_range_text = f" from date: {start_date}"
#                 elif end_date:
#                     date_range_text = f" until date: {end_date}"
#                 else:
#                     date_range_text = " (no date filter applied)"
                    
#                 self.create({
#                     'customer_id': 0,
#                     'name': f'No customers found{date_range_text}',
#                     'lname': '',
#                     'email': '',
#                     'phone': '',
#                     'created_at': fields.Datetime.now(),
#                     'profile_photo_url': '',
#                     # Add pagination info even for empty results
#                     'current_page_info': str(current_page),
#                     'total_pages_info': str(total_pages),
#                     'total_records_info': str(total_records),
#                     'pagination_summary': f"Page {current_page} of {total_pages} ({total_records} total)",
#                 })
            
#             # Create window title with comprehensive pagination info
#             title_parts = [f'Loyalty Customers (Page {current_page} of {total_pages}) - Total: {total_records}']
#             if start_date and end_date:
#                 title_parts.append(f'{start_date} to {end_date}')
#             elif start_date:
#                 title_parts.append(f'from {start_date}')
#             elif end_date:
#                 title_parts.append(f'until {end_date}')
#             else:
#                 title_parts.append('All Records')
                
#             window_title = ' - '.join(title_parts)
            
#             # Store the current filters and pagination info in context
#             context = {
#                 'create': False, 
#                 'edit': False, 
#                 'delete': False,
#                 'current_page': current_page,
#                 'total_pages': total_pages,
#                 'total_records': total_records,
#                 'has_next': has_next,
#                 'has_previous': has_previous,
#                 'start_date': start_date,
#                 'end_date': end_date,
#                 'per_page': per_page,
#             }
            
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': window_title,
#                 'res_model': 'pos.api.customer.list',
#                 'view_mode': 'list,form',
#                 'target': 'current',
#                 'context': context,
#                 'domain': [],
#             }
            
#         except Exception as e:
#             _logger.error(f"Failed to fetch customer data: {e}")
#             # Check if it's an authentication error
#             if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
#                 # Clear the authentication status
#                 if setting:
#                     setting.write({
#                         'auth_response': False,
#                         'last_successful_auth': False,
#                         'api_token': False,
#                     })
#                 # Redirect to authentication instead of showing error
#                 return {
#                     'type': 'ir.actions.act_window',
#                     'name': 'POS API Authentication',
#                     'res_model': 'pos.api.authentication',
#                     'view_mode': 'form',
#                     'target': 'new',
#                 }
#             raise UserError(_('Failed to fetch customer data: %s') % str(e))

#     # ADD NEW NAVIGATION METHODS
#     def next_page(self):
#         """Navigate to next page"""
#         context = self.env.context
#         current_page = context.get('current_page', 1)
#         has_next = context.get('has_next', False)
        
#         if has_next:
#             return self.get_customer_list_action(
#                 page=current_page + 1,
#                 per_page=context.get('per_page', 10),
#                 start_date=context.get('start_date'),
#                 end_date=context.get('end_date')
#             )
#         else:
#             raise UserError(_('You are already on the last page.'))
    
#     def previous_page(self):
#         """Navigate to previous page"""
#         context = self.env.context
#         current_page = context.get('current_page', 1)
#         has_previous = context.get('has_previous', False)
        
#         if has_previous:
#             return self.get_customer_list_action(
#                 page=current_page - 1,
#                 per_page=context.get('per_page', 10),
#                 start_date=context.get('start_date'),
#                 end_date=context.get('end_date')
#             )
#         else:
#             raise UserError(_('You are already on the first page.'))
    
#     def first_page(self):
#         """Navigate to first page"""
#         context = self.env.context
#         return self.get_customer_list_action(
#             page=1,
#             per_page=context.get('per_page', 10),
#             start_date=context.get('start_date'),
#             end_date=context.get('end_date')
#         )
    
#     def last_page(self):
#         """Navigate to last page"""
#         context = self.env.context
#         total_pages = context.get('total_pages', 1)
#         return self.get_customer_list_action(
#             page=total_pages,
#             per_page=context.get('per_page', 10),
#             start_date=context.get('start_date'),
#             end_date=context.get('end_date')
#         )
    
#     def go_to_page(self):
#         """Open dialog to go to specific page"""
#         context = self.env.context
#         total_pages = context.get('total_pages', 1)
        
#         return {
#             'type': 'ir.actions.act_window',
#             'name': f'Go to Page (1-{total_pages})',
#             'res_model': 'pos.api.customer.goto.page',
#             'view_mode': 'form',
#             'target': 'new',
#             'context': context,
#         }





######################################### without pagination ####################################

# class PosApiCustomerList(models.Model):  # Changed to Model instead of TransientModel for persistence
#     _name = 'pos.api.customer.list'
#     _description = 'POS API Customer List'

#     # Customer fields - simplified
#     customer_id = fields.Integer('Customer ID', readonly=True)
#     name = fields.Char('First Name', readonly=True)
#     lname = fields.Char('Last Name', readonly=True)
#     full_name = fields.Char('Full Name', compute='_compute_full_name', readonly=True)
#     email = fields.Char('Email', readonly=True)
#     phone = fields.Char('Phone', readonly=True)
#     created_at = fields.Datetime('Created Date', readonly=True)
#     profile_photo_url = fields.Char('Profile Photo URL', readonly=True)

#     @api.depends('name', 'lname')
#     def _compute_full_name(self):
#         """Compute full name from first and last name"""
#         for record in self:
#             if record.name and record.lname:
#                 record.full_name = f"{record.name} {record.lname}"
#             elif record.name:
#                 record.full_name = record.name
#             elif record.lname:
#                 record.full_name = record.lname
#             else:
#                 record.full_name = "Unknown"

#     @api.model
#     def get_customer_list_action(self, start_date=None, end_date=None):
#         """Get customer list from API and display with Odoo's default pagination"""
#         settings_obj = self.env['pos.api.integration.settings']
#         # setting = settings_obj.search([], limit=1)
#         setting = settings_obj.search([])

        
#         if not setting or not setting.api_token:
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         try:
#             # Clear existing records first
#             existing_customers = self.search([])
#             existing_customers.unlink()

#             # Get ALL customers data from API
#             customers_data = setting.get_loyalty_customers(
#                 start_date=start_date,
#                 end_date=end_date
#             )
            
#             # Create customer records from API data
#             if customers_data:
#                 for customer in customers_data:
#                     # Parse created_at datetime
#                     created_at = False
#                     if customer.get('created_at'):
#                         try:
#                             created_at = datetime.strptime(customer.get('created_at'), '%Y-%m-%d %H:%M:%S')
#                         except ValueError:
#                             _logger.warning(f"Could not parse created_at: {customer.get('created_at')}")
                    
#                     # Create customer record
#                     self.create({
#                         'customer_id': customer.get('id', 0),
#                         'name': customer.get('name', ''),
#                         'lname': customer.get('lname', ''),
#                         'email': customer.get('email', ''),
#                         'phone': customer.get('phone', ''),
#                         'created_at': created_at,
#                         'profile_photo_url': customer.get('profile_photo_url', ''),
#                     })
                    
#                 _logger.info(f"Created {len(customers_data)} customer records")
#             else:
#                 # Create a message record when no customers found
#                 date_range_text = ""
#                 if start_date and end_date:
#                     date_range_text = f" for date range: {start_date} to {end_date}"
#                 elif start_date:
#                     date_range_text = f" from date: {start_date}"
#                 elif end_date:
#                     date_range_text = f" until date: {end_date}"
#                 else:
#                     date_range_text = " (no date filter applied)"
                    
#                 self.create({
#                     'customer_id': 0,
#                     'name': f'No customers found{date_range_text}',
#                     'lname': '',
#                     'email': '',
#                     'phone': '',
#                     'created_at': fields.Datetime.now(),
#                     'profile_photo_url': '',
#                 })
            
#             # Create window title
#             title_parts = ['Loyalty Customers']
#             if start_date and end_date:
#                 title_parts.append(f'{start_date} to {end_date}')
#             elif start_date:
#                 title_parts.append(f'from {start_date}')
#             elif end_date:
#                 title_parts.append(f'until {end_date}')
#             else:
#                 title_parts.append('All Records')
                
#             window_title = ' - '.join(title_parts)
            
#             return {
#                 'type': 'ir.actions.act_window',
#                 'name': window_title,
#                 'res_model': 'pos.api.customer.list',
#                 'view_mode': 'list,form',
#                 'target': 'current',
#                 'context': {'create': False, 'edit': False, 'delete': False},
#                 'domain': [],
#             }
            
#         except Exception as e:
#             _logger.error(f"Failed to fetch customer data: {e}")
#             # Check if it's an authentication error
#             if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
#                 # Clear the authentication status
#                 if setting:
#                     setting.write({
#                         'auth_response': False,
#                         'last_successful_auth': False,
#                         'api_token': False,
#                     })
#                 # Redirect to authentication instead of showing error
#                 return {
#                     'type': 'ir.actions.act_window',
#                     'name': 'POS API Authentication',
#                     'res_model': 'pos.api.authentication',
#                     'view_mode': 'form',
#                     'target': 'new',
#                 }
#             raise UserError(_('Failed to fetch customer data: %s') % str(e))

#     def refresh_customers(self):
#         """Refresh the customer list"""
#         return self.get_customer_list_action()

############################################  temp ###################################################

class PosApiCustomerList(models.Model):
    _name = 'pos.api.customer.list'
    _description = 'POS API Customer List'

    customer_id = fields.Integer('Customer ID', readonly=True)
    name = fields.Char('First Name', readonly=True)
    lname = fields.Char('Last Name', readonly=True)
    full_name = fields.Char('Full Name', compute='_compute_full_name', readonly=True)
    email = fields.Char('Email', readonly=True)
    phone = fields.Char('Phone', readonly=True)
    created_at = fields.Datetime('Created Date', readonly=True)
    profile_photo_url = fields.Char('Profile Photo URL', readonly=True)
    
    # Fields to track pagination context
    start_date = fields.Date('Start Date', readonly=True)
    end_date = fields.Date('End Date', readonly=True)

    @api.depends('name', 'lname')
    def _compute_full_name(self):
        """Compute full name from first and last name"""
        for record in self:
            if record.name and record.lname:
                record.full_name = f"{record.name} {record.lname}"
            elif record.name:
                record.full_name = record.name
            elif record.lname:
                record.full_name = record.lname
            else:
                record.full_name = "Unknown"

    @api.model
    def get_customer_list_action(self, start_date=None, end_date=None):
        """Get customer list from API and display - fetches all pages"""
        settings_obj = self.env['pos.api.integration.settings']
        setting = settings_obj.search([], limit=1)

        if not setting or not setting.api_token:
            raise UserError(_('Not authenticated. Please authenticate first.'))

        try:
            # Clear existing records first
            existing_customers = self.search([])
            existing_customers.unlink()

            # Fetch all pages of customer data
            all_customers = []
            current_page = 1
            total_pages = 1
            
            while current_page <= total_pages:
                _logger.info(f"Fetching page {current_page} of {total_pages}")
                
                result = setting.get_loyalty_customers(
                    start_date=start_date,
                    end_date=end_date,
                    page=current_page,
                    per_page=100
                )
                
                customers_data = result.get('customers', [])
                total_pages = result.get('last_page', 1)
                
                all_customers.extend(customers_data)
                current_page += 1
                
                # Safety check to prevent infinite loops
                if current_page > 100:  # Maximum 100 pages
                    _logger.warning("Reached maximum page limit of 100")
                    break
            
            _logger.info(f"Total customers fetched across all pages: {len(all_customers)}")
            
            # Create customer records from all fetched data
            if all_customers:
                for customer in all_customers:
                    created_at = False
                    if customer.get('created_at'):
                        try:
                            created_at = datetime.strptime(customer.get('created_at'), '%Y-%m-%d %H:%M:%S')
                        except ValueError:
                            _logger.warning(f"Could not parse created_at: {customer.get('created_at')}")
                    
                    self.create({
                        'customer_id': customer.get('id', 0),
                        'name': customer.get('name', ''),
                        'lname': customer.get('lname', ''),
                        'email': customer.get('email', ''),
                        'phone': customer.get('phone', ''),
                        'created_at': created_at,
                        'profile_photo_url': customer.get('profile_photo_url', ''),
                        'start_date': datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else False,
                        'end_date': datetime.strptime(end_date, '%Y-%m-%d').date() if end_date else False,
                    })
                    
                _logger.info(f"Created {len(all_customers)} customer records")
            else:
                date_range_text = ""
                if start_date and end_date:
                    date_range_text = f" for date range: {start_date} to {end_date}"
                elif start_date:
                    date_range_text = f" from date: {start_date}"
                elif end_date:
                    date_range_text = f" until date: {end_date}"
                else:
                    date_range_text = " (no date filter applied)"
                    
                self.create({
                    'customer_id': 0,
                    'name': f'No customers found{date_range_text}',
                    'lname': '',
                    'email': '',
                    'phone': '',
                    'created_at': fields.Datetime.now(),
                    'profile_photo_url': '',
                })
            
            # Create window title
            title_parts = ['Loyalty Customers']
            if start_date and end_date:
                title_parts.append(f'{start_date} to {end_date}')
            elif start_date:
                title_parts.append(f'from {start_date}')
            elif end_date:
                title_parts.append(f'until {end_date}')
            else:
                title_parts.append('All Records')
                
            window_title = ' - '.join(title_parts)
            
            return {
                'type': 'ir.actions.act_window',
                'name': window_title,
                'res_model': 'pos.api.customer.list',
                'view_mode': 'list,form',
                'target': 'current',
                'context': {'create': False, 'edit': False, 'delete': False},
                'domain': [],
            }
            
        except Exception as e:
            _logger.error(f"Failed to fetch customer data: {e}")
            if 'authentication' in str(e).lower() or 'token' in str(e).lower() or 'expired' in str(e).lower():
                if setting:
                    setting.write({
                        'auth_response': False,
                        'last_successful_auth': False,
                        'api_token': False,
                    })
                return {
                    'type': 'ir.actions.act_window',
                    'name': 'POS API Authentication',
                    'res_model': 'pos.api.authentication',
                    'view_mode': 'form',
                    'target': 'new',
                }
            raise UserError(_('Failed to fetch customer data: %s') % str(e))

    def refresh_customers(self):
        """Refresh the customer list"""
        return self.get_customer_list_action()

    def action_open_date_filter(self):
        """Open date filter wizard"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Set Customer List Date Range',
            'res_model': 'pos.api.customer.list.filter',
            'view_mode': 'form',
            'target': 'new',
            'context': self.env.context,
        }





#################################################################################################
# class PosApiCustomerListFilter(models.TransientModel):
#     _name = 'pos.api.customer.list.filter'
#     _description = 'Customer List Date Range Filter'

#     start_date = fields.Date('Start Date')
#     end_date = fields.Date('End Date')
#     per_page = fields.Selection([
#         ('5', '5'),
#         ('10', '10'),
#         ('20', '20'),
#         ('50', '50'),
#         ('100', '100'),
#     ], string='Records per Page', default='10', required=True)
    
#     date_range_preset = fields.Selection([
#         ('today', 'Today'),
#         ('yesterday', 'Yesterday'),
#         ('last_7_days', 'Last 7 Days'),
#         ('last_30_days', 'Last 30 Days'),
#         ('last_90_days', 'Last 90 Days'),
#         ('this_month', 'This Month'),
#         ('custom', 'Custom Range'),
#         ('all', 'All Records (No Date Filter)'),
#     ], string='Quick Date Range', default='all')

#     @api.onchange('date_range_preset')
#     def _onchange_date_range_preset(self):
#         """Update start_date and end_date based on preset selection"""
#         today = fields.Date.today()
        
#         if self.date_range_preset == 'today':
#             self.start_date = today
#             self.end_date = today
#         elif self.date_range_preset == 'yesterday':
#             yesterday = today - timedelta(days=1)
#             self.start_date = yesterday
#             self.end_date = yesterday
#         elif self.date_range_preset == 'last_7_days':
#             self.start_date = today - timedelta(days=7)
#             self.end_date = today
#         elif self.date_range_preset == 'last_30_days':
#             self.start_date = today - timedelta(days=30)
#             self.end_date = today
#         elif self.date_range_preset == 'last_90_days':
#             self.start_date = today - timedelta(days=90)
#             self.end_date = today
#         elif self.date_range_preset == 'this_month':
#             self.start_date = today.replace(day=1)
#             self.end_date = today
#         elif self.date_range_preset == 'all':
#             self.start_date = False
#             self.end_date = False

#     @api.constrains('start_date', 'end_date')
#     def _check_date_range(self):
#         """Validate date range"""
#         for record in self:
#             if record.start_date and record.end_date and record.start_date > record.end_date:
#                 raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#             # Check if date range is not too far in the future
#             if record.end_date and record.end_date > fields.Date.today():
#                 raise UserError(_('End date cannot be in the future.'))

#     # def apply_filters(self):
#     #     """Apply filters and get customer list"""
#     #     self.ensure_one()
        
#     #     customer_obj = self.env['pos.api.customer.list']
#     #     return customer_obj.get_customer_list_action(
#     #         page=1,
#     #         per_page=int(self.per_page),
#     #         start_date=self.start_date.strftime('%Y-%m-%d') if self.start_date else None,
#     #         end_date=self.end_date.strftime('%Y-%m-%d') if self.end_date else None
#     #     )
#     def apply_filters(self):
#         """Apply filters and get customer list with built-in pagination"""
#         self.ensure_one()
        
#         customer_obj = self.env['pos.api.customer.list']
#         return customer_obj.get_customer_list_action_with_pagination(
#             start_date=self.start_date.strftime('%Y-%m-%d') if self.start_date else None,
#             end_date=self.end_date.strftime('%Y-%m-%d') if self.end_date else None
#         )


class PosApiCustomerGotoPage(models.TransientModel):
    _name = 'pos.api.customer.goto.page'
    _description = 'Go to Specific Page'

    page_number = fields.Integer('Page Number', required=True, default=1)
    
    @api.model
    def default_get(self, fields):
        """Set default page number and constraints"""
        res = super(PosApiCustomerGotoPage, self).default_get(fields)
        context = self.env.context
        current_page = context.get('current_page', 1)
        res['page_number'] = current_page
        return res
    
    @api.constrains('page_number')
    def _check_page_number(self):
        """Validate page number"""
        context = self.env.context
        total_pages = context.get('total_pages', 1)
        
        for record in self:
            if record.page_number < 1:
                raise UserError(_('Page number must be at least 1.'))
            if record.page_number > total_pages:
                raise UserError(_('Page number cannot exceed %s (total pages).') % total_pages)
    
    def go_to_page_action(self):
        """Navigate to specified page"""
        context = self.env.context
        customer_obj = self.env['pos.api.customer.list']
        
        return customer_obj.get_customer_list_action(
            page=self.page_number,
            per_page=context.get('per_page', 10),
            start_date=context.get('start_date'),
            end_date=context.get('end_date')
        )

######################################## without custom pagi ##########################################


# class PosApiCustomerListFilter(models.TransientModel):
#     _name = 'pos.api.customer.list.filter'
#     _description = 'Customer List Date Range Filter'

#     start_date = fields.Date('Start Date')
#     end_date = fields.Date('End Date')
    
#     date_range_preset = fields.Selection([
#         ('today', 'Today'),
#         ('yesterday', 'Yesterday'),
#         ('last_7_days', 'Last 7 Days'),
#         ('last_30_days', 'Last 30 Days'),
#         ('last_90_days', 'Last 90 Days'),
#         ('this_month', 'This Month'),
#         ('custom', 'Custom Range'),
#         ('all', 'All Records (No Date Filter)'),
#     ], string='Quick Date Range', default='all')

#     @api.onchange('date_range_preset')
#     def _onchange_date_range_preset(self):
#         """Update start_date and end_date based on preset selection"""
#         today = fields.Date.today()
        
#         if self.date_range_preset == 'today':
#             self.start_date = today
#             self.end_date = today
#         elif self.date_range_preset == 'yesterday':
#             yesterday = today - timedelta(days=1)
#             self.start_date = yesterday
#             self.end_date = yesterday
#         elif self.date_range_preset == 'last_7_days':
#             self.start_date = today - timedelta(days=7)
#             self.end_date = today
#         elif self.date_range_preset == 'last_30_days':
#             self.start_date = today - timedelta(days=30)
#             self.end_date = today
#         elif self.date_range_preset == 'last_90_days':
#             self.start_date = today - timedelta(days=90)
#             self.end_date = today
#         elif self.date_range_preset == 'this_month':
#             self.start_date = today.replace(day=1)
#             self.end_date = today
#         elif self.date_range_preset == 'all':
#             self.start_date = False
#             self.end_date = False

#     @api.constrains('start_date', 'end_date')
#     def _check_date_range(self):
#         """Validate date range"""
#         for record in self:
#             if record.start_date and record.end_date and record.start_date > record.end_date:
#                 raise UserError(_('Start date must be earlier than or equal to end date.'))
            
#             # Check if date range is not too far in the future
#             if record.end_date and record.end_date > fields.Date.today():
#                 raise UserError(_('End date cannot be in the future.'))

#     def apply_filters(self):
#         """Apply filters and get customer list"""
#         self.ensure_one()
        
#         customer_obj = self.env['pos.api.customer.list']
#         return customer_obj.get_customer_list_action(
#             start_date=self.start_date.strftime('%Y-%m-%d') if self.start_date else None,
#             end_date=self.end_date.strftime('%Y-%m-%d') if self.end_date else None
#         )


############################################## temp ################################################


class PosApiCustomerListFilter(models.TransientModel):
    _name = 'pos.api.customer.list.filter'
    _description = 'Customer List Date Range Filter'

    start_date = fields.Date('Start Date')
    end_date = fields.Date('End Date')
    
    date_range_preset = fields.Selection([
        ('today', 'Today'),
        ('yesterday', 'Yesterday'),
        ('last_7_days', 'Last 7 Days'),
        ('last_30_days', 'Last 30 Days'),
        ('last_90_days', 'Last 90 Days'),
        ('this_month', 'This Month'),
        ('custom', 'Custom Range'),
        ('all', 'All Records (No Date Filter)'),
    ], string='Quick Date Range', default='all')

    @api.onchange('date_range_preset')
    def _onchange_date_range_preset(self):
        """Update start_date and end_date based on preset selection"""
        today = fields.Date.today()
        
        if self.date_range_preset == 'today':
            self.start_date = today
            self.end_date = today
        elif self.date_range_preset == 'yesterday':
            yesterday = today - timedelta(days=1)
            self.start_date = yesterday
            self.end_date = yesterday
        elif self.date_range_preset == 'last_7_days':
            self.start_date = today - timedelta(days=7)
            self.end_date = today
        elif self.date_range_preset == 'last_30_days':
            self.start_date = today - timedelta(days=30)
            self.end_date = today
        elif self.date_range_preset == 'last_90_days':
            self.start_date = today - timedelta(days=90)
            self.end_date = today
        elif self.date_range_preset == 'this_month':
            self.start_date = today.replace(day=1)
            self.end_date = today
        elif self.date_range_preset == 'all':
            self.start_date = False
            self.end_date = False

    @api.constrains('start_date', 'end_date')
    def _check_date_range(self):
        """Validate date range"""
        for record in self:
            if record.start_date and record.end_date and record.start_date > record.end_date:
                raise UserError(_('Start date must be earlier than or equal to end date.'))
            
            if record.end_date and record.end_date > fields.Date.today():
                raise UserError(_('End date cannot be in the future.'))

    def apply_filters(self):
        """Apply filters and get customer list"""
        self.ensure_one()
        
        customer_obj = self.env['pos.api.customer.list']
        return customer_obj.get_customer_list_action(
            start_date=self.start_date.strftime('%Y-%m-%d') if self.start_date else None,
            end_date=self.end_date.strftime('%Y-%m-%d') if self.end_date else None
        )
#####################################################################################################

# class PosApiSettings(models.TransientModel):
#     _name = 'pos.api.settings'
#     _description = 'POS API Settings Form'

#     company_name = fields.Char('Company Name', required=True)
#     branch_name = fields.Selection(
#         selection='_get_pos_configs',
#         string='POS/Store Name',
#         required=True
#     )
#     api_token = fields.Char('API Token', required=True)
#     auth_status = fields.Selection([
#         ('authenticated', 'Authenticated'),
#         ('not_authenticated', 'Not Authenticated')
#     ], string='Authentication Status', readonly=True)
#     api_url = fields.Char(
#         'API URL',
#         default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
#         help='Limerr POS API Authentication URL'
#     )
#     last_auth_attempt = fields.Datetime('Last Auth Attempt', readonly=True)
#     last_successful_auth = fields.Datetime('Last Successful Auth', readonly=True)

#     @api.model
#     def _get_pos_configs(self):
#         """Get available POS configurations as selection options"""
#         pos_configs = self.env['pos.config'].search([('active', '=', True)])
#         return [(config.name, config.name) for config in pos_configs]

#     @api.model
#     def default_get(self, fields):
#         """Load current settings"""
#         res = super(PosApiSettings, self).default_get(fields)

#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if setting:
#             res['company_name'] = setting.company_name or self.env.company.name
#             res['branch_name'] = setting.branch_name or self._get_current_pos_name()
#             res['auth_status'] = setting.auth_status
#             res['last_auth_attempt'] = setting.last_auth_attempt
#             res['last_successful_auth'] = setting.last_successful_auth
#             res['api_token'] = setting.api_token
#         else:
#             res['company_name'] = self.env.company.name
#             res['branch_name'] = self._get_current_pos_name()
#             res['auth_status'] = 'not_authenticated'

#         return res

#     def _get_current_pos_name(self):
#         """Get current POS name (store name) from session or config"""
#         pos_session = self.env['pos.session'].search([
#             ('state', '=', 'opened'),
#             ('user_id', '=', self.env.user.id)
#         ], limit=1)

#         if pos_session:
#             return pos_session.config_id.name

#         pos_config = self.env['pos.config'].search([
#             ('active', '=', True)
#         ], limit=1)

#         if pos_config:
#             return pos_config.name

#         return "Default POS"

#     def update_authentication(self):
#         """Update authentication with new details and redirect to customer list"""
#         if not self.company_name or not self.branch_name or not self.api_token:
#             raise UserError(
#                 _('Please enter company name, select POS/store name, and provide API token'))

#         try:
#             headers = {
#                 'Content-Type': 'application/json',
#                 'connected-app-api': self.api_token
#             }

#             payload = {
#                 "app_details": {
#                     "company_name": self.company_name,
#                     "branch_name": self.branch_name
#                 }
#             }

#             response = requests.post(
#                 self.api_url,
#                 headers=headers,
#                 data=json.dumps(payload),
#                 timeout=10
#             )

#             if response.status_code == 200:
#                 response_data = response.json()

#                 # Update settings
#                 settings_obj = self.env['pos.api.integration.settings']
#                 existing_setting = settings_obj.search([], limit=1)

#                 if existing_setting:
#                     existing_setting.write({
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })
#                 else:
#                     settings_obj.create({
#                         'name': 'POS API Settings',
#                         'company_name': self.company_name,
#                         'branch_name': self.branch_name,
#                         'auth_response': json.dumps(response_data),
#                         'last_successful_auth': fields.Datetime.now(),
#                         'last_auth_attempt': fields.Datetime.now(),
#                         'api_token': self.api_token,
#                     })

#                 # Redirect to customer list
#                 customer_obj = self.env['pos.api.customer.list']
#                 return customer_obj.get_customer_list_action()

#             else:
#                 raise UserError(_('API Error: %s - %s') %
#                                 (response.status_code, response.text))

#         except requests.exceptions.RequestException as e:
#             _logger.error(f"API Request failed: {e}")
#             raise UserError(_('Failed to connect to POS API: %s') % str(e))

#     def test_authentication(self):
#         """Test current authentication"""
#         settings_obj = self.env['pos.api.integration.settings']
#         setting = settings_obj.search([], limit=1)

#         if not setting or setting.auth_status != 'authenticated':
#             raise UserError(_('Not authenticated. Please authenticate first.'))

#         return {
#             'type': 'ir.actions.client',
#             'tag': 'display_notification',
#             'params': {
#                 'title': _('Authentication Status'),
#                 'message': _('Currently authenticated as: %s - %s\nLast successful authentication: %s') % (
#                     setting.company_name,
#                     setting.branch_name,
#                     setting.last_successful_auth.strftime(
#                         '%Y-%m-%d %H:%M:%S') if setting.last_successful_auth else 'Never'
#                 ),
#                 'type': 'info',
#                 'sticky': True,
#             }
#         }

################################### without pagi ###########################################
class PosApiSettings(models.TransientModel):
    _name = 'pos.api.settings'
    _description = 'POS API Settings Form'

    company_name = fields.Char('Company Name', required=True)
    branch_name = fields.Selection(
        selection='_get_pos_configs',
        string='POS/Store Name',
        required=True
    )
    api_token = fields.Char('API Token', required=True)
    auth_status = fields.Selection([
        ('authenticated', 'Authenticated'),
        ('not_authenticated', 'Not Authenticated')
    ], string='Authentication Status', readonly=True)
    api_url = fields.Char(
        'API URL',
        default='https://stagingadminpos.limerr.co/api/connected-apps/v1/authenticate-app',
        help='Limerr POS API Authentication URL'
    )
    last_auth_attempt = fields.Datetime('Last Auth Attempt', readonly=True)
    last_successful_auth = fields.Datetime('Last Successful Auth', readonly=True)

    @api.model
    def _get_pos_configs(self):
        """Get available POS configurations as selection options"""
        pos_configs = self.env['pos.config'].search([('active', '=', True)])
        return [(config.name, config.name) for config in pos_configs]

    @api.model
    def default_get(self, fields):
        """Load current settings"""
        res = super(PosApiSettings, self).default_get(fields)

        settings_obj = self.env['pos.api.integration.settings']
        setting = settings_obj.search([], limit=1)

        if setting:
            res['company_name'] = setting.company_name or self.env.company.name
            res['branch_name'] = setting.branch_name or self._get_current_pos_name()
            res['auth_status'] = setting.auth_status
            res['last_auth_attempt'] = setting.last_auth_attempt
            res['last_successful_auth'] = setting.last_successful_auth
            res['api_token'] = setting.api_token
        else:
            res['company_name'] = self.env.company.name
            res['branch_name'] = self._get_current_pos_name()
            res['auth_status'] = 'not_authenticated'

        return res

    def _get_current_pos_name(self):
        """Get current POS name (store name) from session or config"""
        pos_session = self.env['pos.session'].search([
            ('state', '=', 'opened'),
            ('user_id', '=', self.env.user.id)
        ], limit=1)

        if pos_session:
            return pos_session.config_id.name

        pos_config = self.env['pos.config'].search([
            ('active', '=', True)
        ], limit=1)

        if pos_config:
            return pos_config.name

        return "Default POS"

    def update_authentication(self):
        """Update authentication with new details and redirect to customer list"""
        if not self.company_name or not self.branch_name or not self.api_token:
            raise UserError(
                _('Please enter company name, select POS/store name, and provide API token'))

        try:
            headers = {
                'Content-Type': 'application/json',
                'connected-app-api': self.api_token
            }

            payload = {
                "app_details": {
                    "company_name": self.company_name,
                    "branch_name": self.branch_name
                }
            }

            response = requests.post(
                self.api_url,
                headers=headers,
                data=json.dumps(payload),
                timeout=10
            )

            if response.status_code == 200:
                response_data = response.json()

                # Update settings
                settings_obj = self.env['pos.api.integration.settings']
                existing_setting = settings_obj.search([], limit=1)

                if existing_setting:
                    existing_setting.write({
                        'company_name': self.company_name,
                        'branch_name': self.branch_name,
                        'auth_response': json.dumps(response_data),
                        'last_successful_auth': fields.Datetime.now(),
                        'last_auth_attempt': fields.Datetime.now(),
                        'api_token': self.api_token,
                    })
                else:
                    settings_obj.create({
                        'name': 'POS API Settings',
                        'company_name': self.company_name,
                        'branch_name': self.branch_name,
                        'auth_response': json.dumps(response_data),
                        'last_successful_auth': fields.Datetime.now(),
                        'last_auth_attempt': fields.Datetime.now(),
                        'api_token': self.api_token,
                    })

                # Redirect to customer list
                customer_obj = self.env['pos.api.customer.list']
                return customer_obj.get_customer_list_action()

            else:
                raise UserError(_('API Error: %s - %s') %
                                (response.status_code, response.text))

        except requests.exceptions.RequestException as e:
            _logger.error(f"API Request failed: {e}")
            raise UserError(_('Failed to connect to POS API: %s') % str(e))

    def test_authentication(self):
        """Test current authentication"""
        settings_obj = self.env['pos.api.integration.settings']
        setting = settings_obj.search([], limit=1)

        if not setting or setting.auth_status != 'authenticated':
            raise UserError(_('Not authenticated. Please authenticate first.'))

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Authentication Status'),
                'message': _('Currently authenticated as: %s - %s\nLast successful authentication: %s') % (
                    setting.company_name,
                    setting.branch_name,
                    setting.last_successful_auth.strftime(
                        '%Y-%m-%d %H:%M:%S') if setting.last_successful_auth else 'Never'
                ),
                'type': 'info',
                'sticky': True,
            }
        }
    

#######################################################################