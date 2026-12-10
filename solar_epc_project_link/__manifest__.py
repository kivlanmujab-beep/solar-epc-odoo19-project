{
    'name': 'Solar EPC Project & Logistics Integration',
    'version': '19.0.1.1.0',
    'category': 'Services/Project',
    'summary': 'Integrasi Proyek EPC Rooftop Solar PV 500 kWp dengan Pengadaan & Persediaan Material',
    'description': """
Modul Kustom Proyek Akhir Mata Kuliah Project Management (Odoo 19):
- Studi Kasus: Rooftop Solar PV Microgrid 500 kWp
- Integrasi Tugas Proyek (Engineering, Procurement, Construction, Testing) dengan Pergerakan Stok Gudang
- Mekanisme Persetujuan Manajer Proyek (Approval) berbasis kesiapan material
- Validasi aturan bisnis (U-01 s/d U-06) dan Pembatasan Hak Akses (RBAC)
    """,
    'author': 'Muhammad Raffi Fahlevi, Fahmi Zaki Darmawan, Kivlan Mujab Amrallah (UIN Malang)',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'project',
        'hr_timesheet',
        'stock',
        'purchase',
    ],
    'data': [
        'security/solar_epc_security.xml',
        'security/ir.model.access.csv',
        'views/project_task_views.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
}
