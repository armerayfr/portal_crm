/** @odoo-module **/


import publicWidget from "@web/legacy/js/public/public_widget";
import { useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";

publicWidget.registry.portalProductPrice = publicWidget.Widget.extend({
    selector: '.add_product_line_id',
    events: {
        'change select[name="add_product"]': '_onProductChange',
    },



    start: function () {
        var def = this._super.apply(this, arguments);
        return def;
    },


    init: function (parent, options) {
        this._super.apply(this, arguments);

//        this.rpc = this.bindService("rpc");
        this.orm = this.bindService("orm");
    },

    /**
     * @private
     */
    async _onProductChange (ev) {
        var $item = $(ev.currentTarget);
        var lead = this.el.id;
        console.log('Lead',lead);
        console.log('$item[0].id',$item[0].id);
        const productDropdown = document.querySelector("#add_product");
        const priceField = document.querySelector("#add_price");


        const productId = productDropdown.value;

        if (productId) {
                try {
                    const result = await rpc('/portal/get_product_price', { product_id: productId });
                    if (result.price) {
                        priceField.value = result.price;
                    } else {
                        priceField.value = "Error";
                    }
                } catch (error) {
                    console.error("Error fetching product price:", error);
                    priceField.value = "Error";
                }
            }



    },


});
