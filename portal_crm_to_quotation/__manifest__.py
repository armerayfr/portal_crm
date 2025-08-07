# -*- coding: utf-8 -*-
{
    'name': "CRM Portal",
    'summary': "Portal Crm Lead/Opportunity to Quotation Workflow.",

    'description': """
        Full Work Flow from Lead to Quotation on Portal.
        You can be able to Create / Edit / Delete, Leads From Portal.
        Schedule Activity, Log note, Create New or Open Related Quotations.
        Update Quotation, Send By Email, Schedule Activity From Portal.
    """,

    "author": "Raheel Aslam",
    'license': 'OPL-1',
    'version': '18.0',
    "category": 'crm',
    "price": 99.99,
    "currency": 'USD',
    'images': ['static/description/icon.png', 'static/description/Screenshot(160).png', 'static/description/Screenshot(166).png'],

    # any module necessary for this one to work correctly
    'depends': ['base', 'portal', 'crm', 'stock', 'sale', 'sale_crm', 'sale_management', 'mail'],

    # always loaded
    'data': [
        'views/crm_views.xml',
        'views/res_partner_views.xml',
        'views/crm_stage.xml',
        'views/crm_portal_template.xml',
        'views/sale_portal_editability_template.xml',
        'views/res_users_views.xml',
        'views/mail_security.xml',
    ],


    'assets': {

        'web.assets_frontend': [
            'portal_crm_to_quotation/static/src/js/change_crm_stages.js',
            'portal_crm_to_quotation/static/src/js/portal_product_price.js',

            'portal_crm_to_quotation/static/lib/trumbowyg/dist/trumbowyg.min.js',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/langs/ua.min.js',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/langs/ru.min.js',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/plugins/table/trumbowyg.table.min.js',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/plugins/colors/trumbowyg.colors.min.js',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/ui/trumbowyg.min.css',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/plugins/table/ui/trumbowyg.table.min.css',
            'portal_crm_to_quotation/static/lib/trumbowyg/dist/plugins/colors/ui/trumbowyg.colors.min.css',
            'portal_crm_to_quotation/static/src/js/trumbowyg.js',
            'portal_crm_to_quotation/static/src/js/html_editor.js',
        ],
    },

    'application': True,
    'installable': True,
    'auto_install': False,
}
