import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

// While a Mercado Pago order is validated, payment_screen.js masks the company country as "CL-2" so that
// l10n_cl_edi_pos does not ask again for the voucher number. That mask also disables the Chilean rule of
// l10n_cl_edi_pos that skips the PDF of boletas while the order is synced (generate_pdf: false), so the server
// rendered a PDF inside the same transaction that holds the stock valuation rows. Re-apply that rule for the mask.
patch(PosStore.prototype, {
    getSyncAllOrdersContext(orders, options = {}) {
        let context = super.getSyncAllOrdersContext(...arguments);
        if (this.company.country_id?.code === "CL-2" && orders) {
            const noOrderRequiresInvoicePrinting = orders.every(
                (order) => order.to_invoice && order.invoice_type === "boleta"
            );
            if (noOrderRequiresInvoicePrinting) {
                context = { ...context, generate_pdf: false };
            }
        }
        return context;
    },
});
