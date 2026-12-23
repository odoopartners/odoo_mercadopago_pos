import { AccountMoveService } from "@account/services/account_move_service";
import { patch } from "@web/core/utils/patch";

// Same "CL-2" mask as in pos_store.js: l10n_cl_edi_pos never downloads the invoice PDF in the POS in Chile
// (the boleta or factura is the printed receipt), but the mask made every Mercado Pago sale download it.
patch(AccountMoveService.prototype, {
    async downloadPdf(accountMoveId) {
        if (this.pos?.company?.country_id?.code === "CL-2") {
            return;
        }
        return super.downloadPdf(...arguments);
    },
});
