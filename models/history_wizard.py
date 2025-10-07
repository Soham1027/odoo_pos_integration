from odoo import models, fields, _
from odoo.exceptions import UserError


class DjangoUserHistoryWizard(models.TransientModel):
    _name = "django.user.history.wizard"
    _description = "Fetch Django User History Wizard"

    token = fields.Char("Token", required=True)

    def action_fetch_user_history(self):
        if not self.token:
            raise UserError(_("Please enter a token."))
        count = self.env["django.user.history"].fetch_user_history(self.token)
        # Close popup with success message
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("%s user records fetched from Django API.") % count,
                "sticky": False,
                "type": "success",
                "next": {
                    "type": "ir.actions.act_window_close"
                }
            },
        }
