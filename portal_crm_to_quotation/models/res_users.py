# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    is_portal_employee = fields.Boolean(string='Is Portal Employee')
