from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    @api.constrains('default_code')
    def _check_unique_default_code(self):
        if self.env.context.get('install_mode'):
            return
        for product in self:
            if product.default_code:
                duplicate = self.search([
                    ('id', '!=', product.id),
                    ('default_code', '=ilike', product.default_code.strip()),
                ], limit=1)
                if duplicate:
                    raise ValidationError(
                        f"Data Duplikat (U-04): Kode produk '[{product.default_code}]' sudah digunakan "
                        f"pada produk '{duplicate.name}'. Gunakan kode unik lain!"
                    )


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    solar_task_id = fields.Many2one(
        'project.task',
        string='Tugas Proyek EPC Terkait',
        help='Hubungkan dokumen penerimaan/pengeluaran barang ini dengan tugas proyek EPC.'
    )

    def button_validate(self):
        if (
            self.env.user.has_group('solar_epc_project_link.group_solar_site_engineer')
            and not self.env.user.has_group('solar_epc_project_link.group_solar_warehouse_staff')
            and not self.env.user.has_group('stock.group_stock_manager')
        ):
            raise AccessError(
                "Akses Tanpa Kewenangan Ditolak (U-05): Peran Teknisi Lapangan tidak memiliki "
                "kewenangan untuk memvalidasi penerimaan atau pengeluaran barang gudang."
            )

        for picking in self:
            if picking.picking_type_code == 'outgoing':
                for move in picking.move_ids:
                    if move.product_uom_qty > move.product_id.qty_available:
                        raise ValidationError(
                            f"Data Tidak Valid (U-03): Stok fisik produk '{move.product_id.display_name}' "
                            f"di gudang ({move.product_id.qty_available}) tidak mencukupi untuk "
                            f"permintaan keluar ({move.product_uom_qty})."
                        )
        res = super().button_validate()
        for picking in self.filtered('solar_task_id'):
            picking.solar_task_id._compute_material_readiness()
        return res


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    @api.constrains('unit_amount')
    def _check_timesheet_positive_hours(self):
        for line in self:
            if line.project_id and line.unit_amount <= 0:
                raise ValidationError(
                    "Data Tidak Valid (U-03): Durasi pencatatan jam kerja (Timesheet) "
                    "pada tugas proyek harus lebih besar dari 0 jam."
                )
