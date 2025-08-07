# -*- coding: utf-8 -*-
import pdb

from odoo.tools import email_normalize
from odoo import api, fields, models, Command
from datetime import date


class CrmLead(models.Model):
    _name = "crm.lead"
    _inherit = ['crm.lead', 'portal.mixin', 'product.catalog.mixin', 'mail.thread', 'mail.activity.mixin']

    # def _default_state_changed_date(self):
    #     return self.write_date.date()

    # portal_quotation_count = fields.Float(string='Quotations')
    state_changed_date = fields.Date(string='Date')
    benchmark_days = fields.Integer(related='stage_id.benchmark_days', string="Benchmark (Days)", store=True)
    variation_days = fields.Integer(string='Variation (days)', compute='get_variation_days')
    stage_difference = fields.Integer(string='Stage Difference (days)', compute='get_variation_days')

    def get_variation_days(self):
        for rec in self:
            if rec.state_changed_date:
                variation_difference = rec.state_changed_date - fields.date.today()
                variation_difference_days = variation_difference.days
                variation = rec.benchmark_days - variation_difference_days
                rec.variation_days = variation
                rec.stage_difference = variation_difference_days
            else:
                rec.variation_days = 0
                rec.stage_difference = 0


    @api.model
    def create(self, vals):
        res = super(CrmLead, self).create(vals)
        for rec in res:
            rec.state_changed_date = fields.Date.today()
        return res

    def write(self, vals):
        previous_stage = self.stage_id
        res = super(CrmLead, self).write(vals)
        if previous_stage.id != self.stage_id.id:
            self.state_changed_date = fields.Date.today()
        return res

    def _compute_access_url(self):
        super(CrmLead, self)._compute_access_url()
        for lead in self:
            lead.access_url = '/my/crm/lead/%s' % lead.id

    def _get_portal_return_action(self):
        """ Return the action used to display orders when returning from customer portal. """
        self.ensure_one()
        return self.env.ref('stock.action_picking_tree_ready')


class StockPickingMixin(models.Model):
    _name = 'stock.picking'
    _inherit = ['stock.picking', 'portal.mixin']


class CrmStage(models.Model):
    _inherit = 'crm.stage'

    benchmark_days = fields.Integer(string="Benchmark (Days)")

