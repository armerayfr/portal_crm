/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { renderToElement, renderToFragment } from "@web/core/utils/render";
import { rpc } from "@web/core/network/rpc";
const { DateTime } = luxon;
var trumbowyg = require('portal_crm_to_quotation.trumbowyg');


publicWidget.registry.HtmlEditor = publicWidget.Widget.extend({
    selector: '.o_send_by_email',
    events: {
          'change .o_send_by_email_file_input': '_onMailFileInputChange',

    },

    init() {

            var self = this;
            this._super.apply(this, arguments);
//            this.rpc = this.bindService("rpc");
    },

    /**
     * @override
     */
    start: function () {

        self.$editor = this.$target.find("#request-body-text-editor-box");
        self.$request_text = this.$target.find("#request_text");
        self.$editor.trumbowyg(trumbowyg.trumbowygOptions);


    },





    _onMailFileInputChange: function () {
            const list = $('#list');
            const uploader = $('.o_send_by_email_file_input');
            const filesLength = uploader.get(0).files.length;

            for (let i = 0; i < filesLength; i++) {
              console.log(`File number ${i} has uploader name >> ${uploader[0].files[i].name}`);
              list.append(`<li> ${uploader[0].files[i].name} </li>`)
            }
    },


});
