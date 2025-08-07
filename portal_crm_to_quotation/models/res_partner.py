# -*- coding: utf-8 -*-
import pdb

from odoo.tools import email_normalize
from odoo import api, fields, models, Command


class ResPartner(models.Model):
    _inherit = 'res.partner'

    arabic_name = fields.Char(string='Arabic Name')
