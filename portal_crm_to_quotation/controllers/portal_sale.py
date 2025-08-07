import base64
import pdb

from odoo import fields, http, SUPERUSER_ID, _
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.http import request
from datetime import datetime
from odoo.addons.website_sale.controllers.main import WebsiteSale
from datetime import datetime, timedelta
from odoo.http import content_disposition, Controller, request, route
from odoo.addons.portal.controllers import portal

import logging
_logger = logging.getLogger(__name__)


class CustomerPortalSale(portal.CustomerPortal):

    @http.route(['/add/so/line/portal'], type='http', auth="public", methods=['POST'], website=True)
    def add_rfq_portal_line(
            self, **kwargs
    ):
        # add a Quotation line from portal controller

        sale_order_id = kwargs.get('sale_order_id')
        add_product = kwargs.get('add_product')
        add_qty = kwargs.get('add_qty')
        add_price = kwargs.get('add_price')

        tax_ids = set(request.httprequest.form.getlist('tax_ids'))
        tax_array = []
        if tax_ids:
            for tax in tax_ids:
                tax_array.append(int(tax))


        sale_order = request.env['sale.order'].sudo().search([('id', '=', int(sale_order_id))], limit=1)
        product = request.env['product.product'].sudo().search([('id', '=', int(add_product))], limit=1)
        tax_ids = request.env['account.tax'].sudo().search([('id', 'in', tax_array)])

        vals = {
            'product_id': product.id,
            'product_uom_qty': float(add_qty),
            'price_unit': float(add_price),
            'tax_id': tax_ids.ids,
            'order_id': sale_order.id,
        }
        sale_order_line = request.env['sale.order.line'].sudo().create(vals)

        return request.redirect(sale_order.get_portal_url())

    @http.route(['/delete/po/line/portal'], type='http', auth="public", methods=['POST'], website=True)
    def delete_rfq_line(
            self, **kwargs
    ):
        sale_order_line_id = kwargs.get('rfq_line_id')
        sale_order_line = request.env['purchase.order.line'].sudo().search([('id', '=', int(sale_order_line_id))], limit=1)
        sale_order = sale_order_line.order_id
        sale_order_line.sudo().unlink()
        return request.redirect(sale_order.get_portal_url())

    @http.route(['/quotation/send/by/email'], type='http', auth="public", methods=['POST'], website=True)
    def quotation_send_by_email(self, **kwargs):
        subject = kwargs.get('subject')
        request_body_text_editor_box = kwargs.get('request_body_text_editor_box')
        sale_order_id = kwargs.get('sale_order_id')
        sale_order = request.env['sale.order'].sudo().search([('id', '=', int(sale_order_id))], limit=1)
        email_composed_id = kwargs.get('email_composed_id')
        email_composed = request.env['mail.compose.message'].sudo().search([('id', '=', int(email_composed_id))], limit=1)
        # attachments = set(request.httprequest.form.getlist('attachments'))
        attachments = request.httprequest.files.getlist('attachments')
        # attachments = kwargs.get('attachments')
        for attachment in attachments:
            if attachment.filename != '':
                attachment_read = attachment.read()
                attachment_encode = base64.b64encode(attachment_read)
                created_attachment = request.env['ir.attachment'].sudo().create([
                    {'name': attachment.filename,
                     'datas': attachment_encode,
                     'res_model': 'mail.compose.message',
                     'res_id': 0,
                     'type': 'binary',  # override default_type from context, possibly meant for another model!
                     }
                ])
                email_composed.attachment_ids += created_attachment


        recipients_ids = set(request.httprequest.form.getlist('recipients_ids'))
        recipients_list = []
        if recipients_ids:
            for recp in recipients_ids:
                recipients_list.append(int(recp))

        recipients = request.env['res.partner'].sudo().search([('id', 'in', recipients_list)])
        email_composed.partner_ids = recipients.ids
        email_composed.subject = subject
        email_composed.body = request_body_text_editor_box
        email_composed.sudo().action_send_mail()

        return request.redirect(sale_order.get_portal_url())

    @http.route(['/update/so/line/portal'], type='http', auth="public", methods=['POST'], website=True)
    def update_rfq_line(
            self, **kwargs
    ):
        lines_no = (len(kwargs)/4)
        sale_order_line = False
        for line in range(int(lines_no)+1):
            if line != "0":
                line_val = kwargs.get(str(line))
                if line_val:
                    sale_order_line = request.env['sale.order.line'].sudo().search(
                        [('id', '=', int(line_val))], limit=1)
                    rfq_product = kwargs.get('rfq_product'+line_val)
                    if rfq_product:
                        rfq_product = request.env['product.product'].sudo().search(
                        [('id', '=', int(rfq_product))], limit=1)
                    else:
                        rfq_product = False
                    rfq_quantity = kwargs.get('rfq_quantity'+line_val)
                    price_unit = kwargs.get('rfq_price_unit'+line_val)
                    tax_ids = set(request.httprequest.form.getlist('rfq_tax_ids'+line_val))
                    tax_array = []
                    if tax_ids:
                        for tax in tax_ids:
                            tax_array.append(int(tax))

                    tax_ids = request.env['account.tax'].sudo().search([('id', 'in', tax_array)])

                    if sale_order_line:
                        sale_order_line.update({
                            'product_uom_qty': rfq_quantity if rfq_quantity else 0.0,
                            'product_id': rfq_product.id if rfq_product else False,
                            'price_unit': price_unit if price_unit else 0.0,
                            'tax_id': tax_ids.ids if tax_ids else False,
                        })

        return request.redirect(sale_order_line.order_id.get_portal_url())





class PortalProductController(http.Controller):
    @http.route('/portal/get_product_price', type='json', auth='user', methods=['POST'])
    def get_product_price(self, product_id):
        """Fetch the price of a product by ID."""
        product = request.env['product.product'].sudo().browse(int(product_id))
        if product.exists():
            return {'price': product.lst_price}
        return {'error': 'Product not found'}