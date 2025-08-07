/** @odoo-module **/


import publicWidget from "@web/legacy/js/public/public_widget";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

publicWidget.registry.portalCRMStages = publicWidget.Widget.extend({
    selector: '.crm_stages_crumbs',
    events: {
        'click .stage-click': '_onStageItemClick',
        'click .action_set_won': '_onClickWonButton',
        'click .action_set_restore': '_onClickRestoreButton',
    },



    start: function () {
        var def = this._super.apply(this, arguments);
        return def;
    },


    init: function (parent, options) {
        this._super.apply(this, arguments);

//        rpc = this.bindService("rpc");
        this.orm = this.bindService("orm");
    },


    async _onClickRestoreButton(ev){

        var $item = $(ev.currentTarget);
        var result = await rpc("/crm/button/restore", {
                lead_id: $item[0].id,
            });
        window.location.reload();
    },


    async _onClickWonButton(ev){

        var $item = $(ev.currentTarget);
        var result = await rpc("/crm/button/won", {
                lead_id: $item[0].id,
            });
        if (result) {
            var won_selected = this.$el.find("a#" + result[0])
            won_selected.attr("style", "background: #229b04;");

            var previous_selected = this.$el.find("a#" + result[1])
            previous_selected.attr("style", "background: #bfb9f5;");
        }
    },

    /**
     * @private
     */
    async _onStageItemClick (ev) {
        var $item = $(ev.currentTarget);
        var lead = this.el.id;
        console.log('Lead',lead);
        console.log('$item[0].id',$item[0].id);
        var result = await rpc("/crm/stage/change", {
                lead_id: lead,
                stage_id: $item[0].id,
            });
        if (result) {
            var previous_selected = this.$el.find("a#" + result)
            previous_selected.attr("style", "background: #bfb9f5;");
        }


        $item.attr("style", "background: #229b04;");

    },


});
