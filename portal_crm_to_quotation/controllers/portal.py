# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import pdb
from datetime import datetime
from markupsafe import Markup

from odoo import fields, http, SUPERUSER_ID, _
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.http import request
from odoo.addons.payment.controllers import portal as payment_portal
from odoo.addons.portal.controllers.portal import pager as portal_pager
import logging
_logger = logging.getLogger(__name__)
import io
try:
    import xlrd
except ImportError:
    _logger.debug('Cannot `import xlrd`.')
try:
    import csv
except ImportError:
    _logger.debug('Cannot `import csv`.')
try:
    import xlwt
except ImportError:
    _logger.debug('Cannot `import xlwt`.')
try:
    import cStringIO
except ImportError:
    _logger.debug('Cannot `import cStringIO`.')
try:
    import base64
except ImportError:
    _logger.debug('Cannot `import base64`.')


class CustomerPortal(payment_portal.PaymentPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'crm_lead_count' in counters:
            Leads = request.env['crm.lead'].sudo().search(self._prepare_crm_domain(partner=request.env.user))
            values['crm_lead_count'] = len(Leads)
            values['crm_lead_count'] = 1
        return values

    def _prepare_crm_domain(self, partner):
        if request.env.user.has_group("base.group_portal"):
            return ['|',('partner_id', '=', request.env.user.partner_id.id), ('user_id', '=', request.env.user.id)]
        if request.env.user.id == 2:
            return []
        else:
            return [('user_id', '=', request.env.user.id)]


    def _prepare_return_crm_domain(self, partner):
        return [
            ('state', 'not in', ['draft', 'cancel']),
            ('crm_lead_type_id', 'in', request.env.company.sudo().crm_lead_type_ids.ids),
            ('partner_id', 'child_of', [partner.commercial_partner_id.id])
        ]

    def _get_crm_lead_searchbar_sortings(self):
        return {
            'name': {'label': _('Reference'), 'order': 'name'},
        }

    def _prepare_crm_lead_portal_rendering_values(
        self, page=1, date_begin=None, date_end=None, sortby=None,return_crm_lead_page=False, **kwargs
    ):
        Leads = request.env['crm.lead'].sudo()

        if not sortby:
            sortby = 'name'

        partner = request.env.user.partner_id
        values = self._prepare_portal_layout_values()

        if return_crm_lead_page:
            url = "/my/crm/return"
            domain = self._prepare_return_crm_domain(partner)
        else:
            url = "/my/crm/lead"
            domain = self._prepare_crm_domain(partner)

        searchbar_sortings = self._get_crm_lead_searchbar_sortings()


        sort_order = searchbar_sortings[sortby]['order']

        pager_values = portal_pager(
            url=url,
            total=Leads.search_count(domain),
            page=page,
            step=self._items_per_page,
            url_args={'date_begin': date_begin, 'date_end': date_end, 'sortby': sortby},
        )
        orders = Leads.search(domain, order=sort_order, limit=self._items_per_page, offset=pager_values['offset'])

        customers = request.env['res.partner'].sudo().search(
            ['|', ('company_id', '=', False), ('company_id', '=', request.env.company.id)])

        values.update({
            'date': date_begin,
            'return_crm': orders.sudo() if return_crm_lead_page else Leads,
            'leads': orders.sudo() if not return_crm_lead_page else Leads,
            'customers': customers.sudo(),
            'page_name': 'crm_lead',
            'pager': pager_values,
            'default_url': url,
            'searchbar_sortings': searchbar_sortings,
            'sortby': sortby,
        })

        return values

    @http.route(['/my/crm/lead', '/my/crm/lead/page/<int:page>'], type='http', auth="public", website=True)
    def portal_my_crm_lead(self, **kwargs):
        values = self._prepare_crm_lead_portal_rendering_values(**kwargs)
        return request.render("portal_crm_to_quotation.portal_my_crm_lead", values)

    @http.route(['/my/crm/return', '/my/crm/return/page/<int:page>'], type='http', auth="public",
                website=True)
    def portal_my_crm_return(self, **kwargs):
        values = self._prepare_crm_lead_portal_rendering_values(return_crm_lead_page=True,**kwargs)
        return request.render("portal_crm_to_quotation.portal_my_crm_return", values)

    @http.route(['/my/crm/lead/<int:crm_lead_id>'], type='http', auth="public", website=True)
    def portal_crm_to_quotation_lead_page(self, crm_lead_id, report_type=None, access_token=None, message=False, download=False, **kw):
        try:
            crm_lead_sudo = request.env['crm.lead'].sudo().search([('id', '=', int(crm_lead_id))])
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=crm_lead_sudo, report_type=report_type, report_ref='stock.action_report_lead', download=download)

        backend_url = f'/web#model={crm_lead_sudo._name}'\
                      f'&id={crm_lead_sudo.id}'\
                      f'&action={crm_lead_sudo._get_portal_return_action().id}'\
                      f'&view_type=form'
        stages = request.env['crm.stage'].sudo().search([])
        customers = request.env['res.partner'].sudo().search(['|', ('company_id', '=', False), ('company_id', '=', request.env.company.id)])
        users = request.env['res.users'].sudo().search([('company_id', '=', request.env.company.id)])
        lost_reasons = request.env['crm.lost.reason'].sudo().search([])
        activity_type_ids = request.env['mail.activity.type'].sudo().search(['|', ('res_model', '=', False), ('res_model', '=', 'crm.lead')])
        leads = request.env['crm.lead'].sudo().search([])
        values = {
            'lead': crm_lead_sudo if crm_lead_sudo else False,
            'stages': stages,
            'leads': leads,
            'customers': customers,
            'users': users,
            'lost_reasons': lost_reasons,
            'activity_type_ids': activity_type_ids,
            'message': message,
            'report_type': 'html',
            'backend_url': backend_url,
            'res_company': crm_lead_sudo.company_id,  # Used to display correct company logo
        }

        return request.render('portal_crm_to_quotation.lead_portal_template', values)

    @http.route(['/my/crm/lead/activity/done/<int:activity_id>'], type='http', auth="public", website=True)
    def portal_crm_to_quotation_lead_activity_done(self, activity_id, report_type=None, access_token=None, message=False, download=False,
                             **kw):

        activity = request.env['mail.activity'].sudo().browse(activity_id)
        if activity and request.env.user.has_group("base.group_portal"):
            activity.sudo()._action_done(feedback=False, attachment_ids=None)
        else:
            activity._action_done(feedback=False, attachment_ids=None)

        return request.redirect('/my/crm/lead')

    @http.route(['/crm/schedule/activity'], type='http', auth="public", website=True)
    def crm_schedule_activity(self, report_type=None, access_token=None, message=False, download=False,
                             **kw):

        lead_id = kw.get('lead_id')
        activity_type_id = kw.get('activity_type_id')
        assign_to = kw.get('assign_to')
        due_date = kw.get('due_date')
        summary = kw.get('summary')
        request_body_text_editor_box = kw.get('request_body_text_editor_box')

        formated_duedate = False
        if due_date != '':
            due_date = due_date.replace('/', '-')
            dt = datetime.strptime(due_date, '%m-%d-%Y')
            formated_duedate = dt.strftime('%Y-%m-%d')

        lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))], limit=1)
        user = request.env['res.users'].sudo().search([('id', '=', int(assign_to))], limit=1)
        activity_type_id = request.env['mail.activity.type'].sudo().search([('id', '=', int(activity_type_id))], limit=1)

        if lead:
            lead.sudo().activity_schedule(
                activity_type_id=activity_type_id.id or lead.sudo()._default_activity_type().id,
                note=request_body_text_editor_box,
                date_deadline=formated_duedate or fields.date.today(),
                summary=summary,
                user_id=user.id
            )
        return request.redirect(lead.get_portal_url())

    @http.route(['/crm/log/note'], type='http', auth="public", website=True)
    def crm_log_note(self, report_type=None, access_token=None, message=False, download=False,
                              **kw):

        lead_id = kw.get('lead_id')
        log_note_text_body = kw.get('log_note_text_body')
        portal_user_id = kw.get('portal_user_id')
        user_ids = set(request.httprequest.form.getlist('user_ids'))
        users_array = []
        if user_ids:
            for user in user_ids:
                users_array.append(int(user))

        lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))], limit=1)
        portal_user_id = request.env['res.users'].sudo().search([('id', '=', int(portal_user_id))], limit=1)
        users = request.env['res.users'].sudo().search([('id', 'in', users_array)])
        partners = []
        if users:
            partners = users.mapped('partner_id').mapped('id')


        if lead:
            lead.sudo().message_post(body=Markup(log_note_text_body),
                              message_type='notification',
                              partner_ids=partners,
                              subtype_xmlid='mail.mt_note',
                              author_id=portal_user_id.id)
        return request.redirect(lead.get_portal_url())

    @http.route('/crm/stage/change', type='json', auth='public', website=True)
    def portal_message_fetch(self, lead_id, stage_id, domain=False, limit=10, offset=0, **kw):
        if lead_id and stage_id:
            lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))])
            if lead:
                previous_stage = lead.stage_id.id
                lead.stage_id = int(stage_id)
                return previous_stage
            else:
                return False
        else:
            return False

    @http.route('/crm/button/won', type='json', auth='public', website=True)
    def crm_button_won(self, lead_id, domain=False, limit=10, offset=0, **kw):
        if lead_id:
            lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))])
            if lead:
                previous_stage = lead.stage_id.id
                action = lead.sudo().action_set_won_rainbowman()
                won_stages = lead.sudo()._stage_find(domain=[('is_won', '=', True)], limit=None)
                if won_stages:
                    return int(won_stages[0].id), int(previous_stage)
                return False
            else:
                return False
        else:
            return False

    @http.route('/crm/button/restore', type='json', auth='public', website=True)
    def crm_button_restore(self, lead_id, domain=False, limit=10, offset=0, **kw):
        if lead_id:
            lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id)),('active', '=', False)])
            if lead:
                lead.sudo().toggle_active()
                return True

    @http.route('/crm/button/lost', type='http', auth='public', website=True)
    def crm_button_lost(self, domain=False, limit=10, offset=0, **kw):
        lead_id = kw.get('lead_id')
        lost_reason_id = kw.get('lost_reason_id')
        lost_feedback = kw.get('lost_feedback')

        lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))])
        lost_reason = request.env['crm.lead.lost'].sudo().search([('id', '=', int(lost_reason_id))])
        if lead and lost_reason:
            if lost_feedback:
                lead.sudo()._track_set_log_message(
                    Markup('<div style="margin-bottom: 4px;"><p>%s:</p>%s<br /></div>') % (
                        _('Lost Comment'),
                        lost_feedback
                    )
                )
            action = lead.sudo().action_set_lost(lost_reason_id=lost_reason.id)
        return request.redirect(lead.get_portal_url())

    @http.route(['/crm/create/lead'], type='http', auth="public", website=True)
    def crm_create_lead(self, report_type=None, access_token=None, message=False, download=False, **kw):
        partner_id = kw.get('partner_id')
        lead_name = kw.get('opportunity')
        email_from = kw.get('email')
        phone = kw.get('phone')
        expected_revenue = kw.get('expected_revenue')
        portal_user_id = kw.get('portal_user_id')
        new_customer_check = kw.get('new_customer_check')
        new_customer = kw.get('new_customer')

        lead = request.env['crm.lead']

        lead = lead.sudo().create(
            {
                'name': lead_name,
                'contact_name': new_customer,
                'expected_revenue': float(expected_revenue) if expected_revenue else 0,
                'partner_id': int(partner_id) if partner_id else False,
                'email_from': email_from,
                'phone': phone,
                'user_id': int(portal_user_id),
            }
        )
        if new_customer_check == 'on':
            customer = lead.sudo()._create_customer()
            if customer:
                lead.partner_id = customer.id

        return request.redirect(lead.get_portal_url())

    @http.route(['/update/portal/crm/record'], type='http', auth="public", website=True)
    def portal_update_crm_lead(self, report_type=None, access_token=None, message=False, download=False, **kw):

        tags_ids = set(request.httprequest.form.getlist('tag_ids'))
        tags_array = []
        if tags_ids:
            for tag in tags_ids:
                tags_array.append(int(tag))

        lead_id = kw.get('lead_id')
        lead_name = kw.get('lead_name')
        expected_revenue = kw.get('expected_revenue')
        probability = kw.get('probability')
        partner_id = kw.get('partner_id')
        email_from = kw.get('email_from')
        phone = kw.get('phone')
        date_deadline = kw.get('date_deadline')
        formated_deadline = False
        if date_deadline != '':
            date_deadline = date_deadline.replace('/', '-')
            dt = datetime.strptime(date_deadline, '%m-%d-%Y')
            formated_deadline = dt.strftime('%Y-%m-%d')

        description = kw.get('description')

        lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))])
        if lead:
            lead.sudo().write(
                {
                    'name': lead_name,
                    'expected_revenue': float(expected_revenue) if expected_revenue else 0,
                    'probability': float(probability) if probability else 0,
                    'partner_id': int(partner_id) if partner_id else False,
                    'email_from': email_from,
                    'phone': phone,
                    'date_deadline': formated_deadline,
                    'description': description,
                    'tag_ids': tags_array,
                }
            )
        return request.redirect(lead.get_portal_url())

    @http.route('/crm/button/create/quotation<int:crm_lead_id>', type='http', auth='public', website=True)
    def crm_create_quotation(self, crm_lead_id, domain=False, limit=10, offset=0, **kw):
        lead = request.env['crm.lead'].sudo().search([('id', '=', int(crm_lead_id))])
        quotation = request.env['sale.order'].sudo().create({
            'user_id': lead.user_id.id,
            'partner_id': lead.partner_id.id,
            'date_order': fields.Date.today(),
        })
        if quotation:
            return request.redirect("/my/crm/quotation/order/%s" % quotation.id)
        else:
            return request.redirect(lead.get_portal_url())

    @http.route('/crm/button/create/quotation/with/create/customer', type='http', auth='public', website=True)
    def crm_create_quotation_customer_option(self, domain=False, limit=10, offset=0, **kw):
        lead_id = kw.get('lead_id')
        lead = request.env['crm.lead'].sudo().search([('id', '=', int(lead_id))])
        customer_check = kw.get('customer_check')
        partner_id = kw.get('partner_id')

        partner = False
        if customer_check == '22' and partner_id:
            partner = request.env['res.partner'].sudo().search([('id', '=', int(partner_id))], limit=1)

        if customer_check == '11':
            partner = lead.sudo()._create_customer()

        if partner:
            quotation = request.env['sale.order'].sudo().create({
                'user_id': lead.user_id.id,
                'partner_id': partner.id,
                'date_order': fields.Date.today(),
                'opportunity_id': lead.id,
            })
            return request.redirect(lead.get_portal_url())

        else:
            return request.redirect(lead.get_portal_url())

    def _crm_sale_orders(
        self, page=1, date_begin=None, date_end=None, sortby=None, quotation_page=False,opportunity_id=False, **kwargs
    ):
        SaleOrder = request.env['sale.order']

        if not sortby:
            sortby = 'date'

        partner = request.env.user.partner_id
        values = self._prepare_portal_layout_values()


        domain = [('opportunity_id', '=', opportunity_id)]

        url = "/my/quotes"

        searchbar_sortings = self._get_sale_searchbar_sortings()

        sort_order = searchbar_sortings[sortby]['order']

        pager_values = portal_pager(
            url=url,
            total=SaleOrder.search_count(domain),
            page=page,
            step=self._items_per_page,
            url_args={'date_begin': date_begin, 'date_end': date_end, 'sortby': sortby},
        )
        orders = SaleOrder.search(domain, order=sort_order, limit=self._items_per_page, offset=pager_values['offset'])

        values.update({
            'date': date_begin,
            'quotations': orders.sudo() if quotation_page else SaleOrder,
            'orders': orders.sudo() if not quotation_page else SaleOrder,
            'page_name': 'quote' if quotation_page else 'order',
            'pager': pager_values,
            'default_url': url,
            'searchbar_sortings': searchbar_sortings,
            'sortby': sortby,
        })

        return values

    @http.route(['/crm/button/open/quotations/<int:crm_lead_id>'], type='http', auth="public", website=True)
    def crm_portal_my_quotes_crm(self,crm_lead_id, **kwargs):
        values = self._crm_sale_orders(opportunity_id= crm_lead_id,quotation_page=True, **kwargs)
        request.session['my_quotations_history'] = values['quotations'].ids[:100]
        return request.render("sale.portal_my_quotations", values)

    @http.route(['/my/crm/quotation/order/<int:order_id>'], type='http', auth="public", website=True)
    def portal_order_page_crm(
            self,
            order_id,
            report_type=None,
            access_token=None,
            message=False,
            download=False,
            downpayment=None,
            **kw
    ):
        try:
            order_sudo = self._document_check_access('sale.order', order_id, access_token=access_token)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(
                model=order_sudo,
                report_type=report_type,
                report_ref='sale.action_report_saleorder',
                download=download,
            )

        if request.env.user.share and access_token:
            # If a public/portal user accesses the order with the access token
            # Log a note on the chatter.
            today = fields.Date.today().isoformat()
            session_obj_date = request.session.get('view_quote_%s' % order_sudo.id)
            if session_obj_date != today:
                # store the date as a string in the session to allow serialization
                request.session['view_quote_%s' % order_sudo.id] = today
                # The "Quotation viewed by customer" log note is an information
                # dedicated to the salesman and shouldn't be translated in the customer/website lgg
                context = {'lang': order_sudo.user_id.partner_id.lang or order_sudo.company_id.partner_id.lang}
                msg = _('Quotation viewed by customer %s',
                        order_sudo.partner_id.name if request.env.user._is_public() else request.env.user.partner_id.name)
                del context
                # _message_post_helper(
                #     "sale.order",
                #     order_sudo.id,
                #     message=msg,
                #     token=order_sudo.access_token,
                #     message_type="notification",
                #     subtype_xmlid="mail.mt_note",
                #     partner_ids=order_sudo.user_id.sudo().partner_id.ids,
                # )
                order_sudo.message_post(body=Markup(msg),
                                         message_type='notification',
                                         partner_ids=order_sudo.user_id.sudo().partner_id.ids,
                                         subtype_xmlid='mail.mt_note')

        backend_url = f'/web#model={order_sudo._name}' \
                      f'&id={order_sudo.id}' \
                      f'&action={order_sudo._get_portal_return_action().id}' \
                      f'&view_type=form'
        values = {
            'quotation': order_sudo,
            'product_documents': order_sudo._get_product_documents(),
            'message': message,
            'report_type': 'html',
            'backend_url': backend_url,
            'res_company': order_sudo.company_id,  # Used to display correct company logo
        }

        # Payment values
        if order_sudo._has_to_be_paid():
            values.update(
                self._get_payment_values(
                    order_sudo,
                    downpayment=downpayment == 'true' if downpayment is not None else order_sudo.prepayment_percent < 1.0
                )
            )

        if order_sudo.state in ('draft', 'sent', 'cancel'):
            history_session_key = 'my_quotations_history'
        else:
            history_session_key = 'my_orders_history'

        values = self._get_page_view_values(
            order_sudo, access_token, values, history_session_key, False)
        return request.render('portal_crm_to_quotation.sale_order_crm_portal_template', values)



