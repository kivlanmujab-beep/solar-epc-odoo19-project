from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class SolarTaskMaterialLine(models.Model):
    _name = 'solar.task.material.line'
    _description = 'Kebutuhan Material Tugas Proyek EPC'

    task_id = fields.Many2one(
        'project.task',
        string='Tugas Proyek',
        required=True,
        ondelete='cascade'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Material / Komponen',
        required=True,
        domain="[('type', '=', 'consu'), ('is_storable', '=', True)]"
    )
    required_qty = fields.Float(
        string='Kuantitas Dibutuhkan',
        required=True,
        default=1.0
    )
    uom_id = fields.Many2one(
        related='product_id.uom_id',
        string='Satuan',
        readonly=True
    )
    qty_available = fields.Float(
        related='product_id.qty_available',
        string='Stok Gudang (On Hand)',
        readonly=True
    )
    is_stock_sufficient = fields.Boolean(
        string='Stok Cukup',
        compute='_compute_is_stock_sufficient',
        store=False
    )

    @api.depends('required_qty', 'qty_available')
    def _compute_is_stock_sufficient(self):
        for line in self:
            line.is_stock_sufficient = line.qty_available >= line.required_qty

    @api.constrains('required_qty')
    def _check_positive_required_qty(self):
        for line in self:
            if line.required_qty <= 0:
                raise ValidationError(
                    "Data Tidak Valid (U-03): Kuantitas kebutuhan material harus lebih besar dari 0."
                )

    def write(self, vals):
        res = super().write(vals)
        if 'required_qty' in vals or 'product_id' in vals:
            for line in self:
                line.task_id._compute_material_readiness()
                if (
                    line.task_id.approval_state == 'approved'
                    and line.task_id.material_readiness != 'ready'
                ):
                    line.task_id.write({
                        'approval_state': 'draft',
                        'approved_by_id': False,
                        'approved_date': False,
                    })
        return res


class ProjectTask(models.Model):
    _inherit = 'project.task'

    picking_ids = fields.One2many(
        'stock.picking',
        'solar_task_id',
        string='Dokumen Pergerakan Gudang'
    )
    material_line_ids = fields.One2many(
        'solar.task.material.line',
        'task_id',
        string='Daftar Kebutuhan Material'
    )
    requires_material_check = fields.Boolean(
        string='Wajib Verifikasi Logistik',
        default=False,
        help='Centang jika tugas ini membutuhkan kesiapan material gudang dan persetujuan Manajer.'
    )
    material_readiness = fields.Selection(
        [
            ('not_required', 'Tidak Membutuhkan Material'),
            ('waiting', 'Menunggu Stok / Validasi Gudang'),
            ('ready', 'Material Siap & Tervalidasi'),
        ],
        string='Status Kesiapan Material',
        compute='_compute_material_readiness',
        store=True
    )
    approval_state = fields.Selection(
        [
            ('draft', 'Draft / Dikerjakan'),
            ('waiting', 'Menunggu Persetujuan Manajer'),
            ('approved', 'Disetujui (Approved)'),
            ('rejected', 'Ditolak / Revisi'),
        ],
        string='Status Persetujuan Tahap',
        default='draft',
        tracking=True
    )
    approved_by_id = fields.Many2one(
        'res.users',
        string='Disetujui Oleh',
        readonly=True
    )
    approved_date = fields.Datetime(
        string='Tanggal Persetujuan',
        readonly=True
    )
    rejection_reason = fields.Char(
        string='Catatan Revisi / Penolakan'
    )

    @api.depends(
        'requires_material_check',
        'picking_ids.state',
        'picking_ids.move_ids.state',
        'material_line_ids.required_qty',
        'material_line_ids.product_id.qty_available'
    )
    def _compute_material_readiness(self):
        for task in self:
            if not task.requires_material_check:
                task.material_readiness = 'not_required'
                continue

            valid_pickings = task.picking_ids.filtered(lambda p: p.state != 'cancel')
            pickings_done = bool(valid_pickings) and all(p.state == 'done' for p in valid_pickings)
            lines_sufficient = bool(task.material_line_ids) and all(
                line.product_id.qty_available >= line.required_qty
                for line in task.material_line_ids
            )

            if pickings_done or lines_sufficient:
                task.material_readiness = 'ready'
            else:
                task.material_readiness = 'waiting'

    @api.constrains('allocated_hours')
    def _check_allocated_hours_positive(self):
        for task in self:
            if task.allocated_hours < 0:
                raise ValidationError(
                    "Data Tidak Valid (U-03): Alokasi Jam Kerja (Allocated Hours) "
                    "tidak boleh bernilai negatif!"
                )

    @api.constrains('name', 'project_id')
    def _check_unique_task_name_in_project(self):
        if self.env.context.get('install_mode'):
            return
        for task in self:
            if task.name and task.project_id:
                duplicate = self.search([
                    ('id', '!=', task.id),
                    ('project_id', '=', task.project_id.id),
                    ('name', '=ilike', task.name.strip()),
                ], limit=1)
                if duplicate:
                    raise ValidationError(
                        f"Data Duplikat (U-04): Tugas dengan nama '{task.name}' "
                        f"sudah terdaftar pada proyek '{task.project_id.name}'."
                    )

    def write(self, vals):
        if 'stage_id' in vals:
            new_stage = self.env['project.task.type'].browse(vals['stage_id'])
            for task in self:
                if (
                    task.requires_material_check
                    and new_stage.name in ('Construction', 'Testing')
                    and task.approval_state != 'approved'
                ):
                    raise ValidationError(
                        f"Integrasi Antarproses Ditolak (U-06): Tugas '{task.name}' tidak dapat "
                        f"dipindahkan ke tahap '{new_stage.name}' sebelum material logistik siap "
                        f"dan disetujui oleh Manajer Proyek."
                    )
        return super().write(vals)

    def action_request_approval(self):
        for task in self:
            if task.requires_material_check and task.material_readiness != 'ready':
                raise ValidationError(
                    "Pengajuan Persetujuan Ditolak (U-06): Material proyek (Modul PV / Inverter / Mounting) "
                    "belum tersedia cukup di gudang atau dokumen penerimaan belum tervalidasi (Done)."
                )
            task.approval_state = 'waiting'

    def action_approve_task(self):
        if not self.env.user.has_group('solar_epc_project_link.group_solar_project_manager'):
            raise AccessError(
                "Akses Tanpa Kewenangan Ditolak (U-05): Hanya pengguna dengan peran "
                "'Manajer Proyek' yang berwenang menyetujui penyelesaian tugas proyek."
            )
        for task in self:
            if task.requires_material_check and task.material_readiness != 'ready':
                raise ValidationError(
                    "Persetujuan Ditolak (U-06): Dokumen logistik atau stok material "
                    "belum memenuhi kebutuhan tugas proyek ini."
                )
            task.write({
                'approval_state': 'approved',
                'approved_by_id': self.env.user.id,
                'approved_date': fields.Datetime.now(),
                'rejection_reason': False,
            })

    def action_reject_task(self):
        if not self.env.user.has_group('solar_epc_project_link.group_solar_project_manager'):
            raise AccessError(
                "Akses Tanpa Kewenangan Ditolak (U-05): Hanya Manajer Proyek "
                "yang dapat menolak atau meminta revisi tugas."
            )
        for task in self:
            task.write({
                'approval_state': 'rejected',
                'approved_by_id': False,
                'approved_date': False,
            })
