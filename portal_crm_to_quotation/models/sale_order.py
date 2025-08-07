# -*- coding: utf-8 -*-
import pdb

from odoo.tools import email_normalize
from odoo import api, fields, models, Command


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_updated_from_portal = fields.Boolean(string="Is Updated From Portal?", default=False, copy=False)
    arabic_name = fields.Char(string='Arabic Name', related='partner_id.arabic_name', store=True)

    def _has_to_be_signed(self):
        """A sale order has to be signed when:
        - its state is 'draft' or `sent`
        - it's not expired;
        - it requires a signature;
        - it's not already signed.

        Note: self.ensure_one()

        :return: Whether the sale order has to be signed.
        :rtype: bool
        """
        self.ensure_one()
        return (
            self.state in ['draft', 'sent']
            and not self.is_expired
            and self.require_signature
            and not self.signature
        )


    def _has_to_be_paid(self):
        """A sale order has to be paid when:
        - its state is 'draft' or `sent`;
        - it's not expired;
        - it requires a payment;
        - the last transaction's state isn't `done`;
        - the total amount is strictly positive.
        - confirmation amount is not reached

        Note: self.ensure_one()

        :return: Whether the sale order has to be paid.
        :rtype: bool
        """
        self.ensure_one()
        return (
            self.state in ['draft', 'sent']
            and not self.is_expired
            and self.require_payment
            and self.amount_total > 0
            and not self._is_confirmation_amount_reached()
        )

    def action_portal_quotation_send(self):
        """ Opens a wizard to compose an email, with relevant mail template loaded by default """
        self.ensure_one()
        self.sudo().order_line.sudo()._validate_analytic_distribution()
        lang = self.env.context.get('lang')
        mail_template = self.sudo()._find_mail_template()
        if mail_template and mail_template.lang:
            lang = mail_template.sudo()._render_lang(self.ids)[self.id]
        ctx = {
            'mark_so_as_sent': True,
            'proforma': self.env.context.get('proforma', False),
            'force_email': True,
            'model_description': self.with_context(lang=lang).type_name,
        }
        composed_email = self.env['mail.compose.message'].with_context(ctx).sudo().create({
            'model': 'sale.order',
            'res_ids': self.ids,
            'template_id': mail_template.id if mail_template else None,
            'composition_mode': 'comment',
            'email_layout_xmlid': 'mail.mail_notification_layout_with_responsible_signature',
        })
        return composed_email

    def get_recipients(self):
        return self.env['res.partner'].search([])

    def get_products_for_portal(self):
        return self.env['product.product'].search([])

    def get_number_for_line(self):
        return 1

    def get_taxes_for_portal(self):
        return self.env['account.tax'].search([('type_tax_use', '=', 'sale'), ('company_id', '=', self.env.company.id), ('country_id', '=', self.tax_country_id.id)])