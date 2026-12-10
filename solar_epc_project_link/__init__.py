from . import models


def post_init_hook(env):
    Product = env['product.product']
    Project = env['project.project']
    Stage = env['project.task.type']
    Task = env['project.task']
    MatLine = env['solar.task.material.line']

    # 1. Pastikan 3 produk material utama tersedia (tanpa duplikasi)
    products_spec = [
        ('PV-550', 'Modul PV 550 Wp Monocrystalline', 2100000.0),
        ('INV-500', 'Inverter On-Grid 500 kW Three-Phase', 350000000.0),
        ('MNT-500', 'Mounting Structure Rooftop Set (500 kWp)', 180000000.0),
    ]
    product_map = {}
    for code, name, cost in products_spec:
        prod = Product.search([('default_code', '=ilike', code)], limit=1)
        if not prod:
            prod = Product.create({
                'name': name,
                'default_code': code,
                'type': 'consu',
                'is_storable': True,
                'standard_price': cost,
            })
        product_map[code] = prod

    # 2. Pastikan proyek Rooftop Solar PV Microgrid 500 kWp tersedia
    project = Project.search([('name', '=ilike', 'Rooftop Solar PV Microgrid 500 kWp')], limit=1)
    if not project:
        project = Project.create({
            'name': 'Rooftop Solar PV Microgrid 500 kWp',
            'allow_timesheets': True,
        })

    # 3. Pastikan 4 tahapan tersedia
    stage_names = [
        ('Engineering', 10),
        ('Procurement', 20),
        ('Construction', 30),
        ('Testing', 40),
    ]
    stage_map = {}
    for s_name, seq in stage_names:
        stg = Stage.search([('name', '=ilike', s_name), ('project_ids', 'in', project.id)], limit=1)
        if not stg:
            stg = Stage.create({
                'name': s_name,
                'sequence': seq,
                'project_ids': [(4, project.id)],
            })
        stage_map[s_name] = stg

    # 4. Pastikan 8 tugas utama tersedia (Total 500 Jam)
    tasks_spec = [
        ('Electrical Single Line Diagram (SLD)', 'Engineering', 40.0, False,
         'Penyusunan diagram garis tunggal kelistrikan sistem PV 500 kWp. Alokasi: 40 Jam.'),
        ('Feasibility Study & Structural Analysis', 'Engineering', 40.0, False,
         'Studi kelayakan dan analisis kekuatan struktur atap bangunan. Alokasi: 40 Jam.'),
        ('Inverter & PV Module Logistics', 'Procurement', 80.0, True,
         'Pengadaan modul PV 550 Wp dan Inverter On-Grid 500 kW. Alokasi estimasi kerja: 80 jam (EVM Planned Value).'),
        ('Mounting Structure Procurement', 'Procurement', 60.0, True,
         'Pengadaan rangka penyangga (Mounting Structure) modul surya. Alokasi: 60 Jam.'),
        ('Mounting Rack & Civil Assembly', 'Construction', 100.0, True,
         'Perakitan dudukan sipil dan instalasi rak modul PV di atap. Alokasi: 100 Jam.'),
        ('DC Cabling & Inverter Installation', 'Construction', 100.0, True,
         'Penarikan kabel DC dan pemasangan Inverter On-Grid 500 kW. Alokasi: 100 Jam.'),
        ('Cold Commissioning & Insulation', 'Testing', 40.0, False,
         'Pengujian tahanan isolasi dan pemeriksaan tanpa tegangan. Alokasi: 40 Jam.'),
        ('Grid Interconnection & Handover', 'Testing', 40.0, False,
         'Sinkronisasi interkoneksi jaringan listrik dan serah terima proyek. Alokasi: 40 Jam.'),
    ]
    for t_name, s_name, hours, req_mat, desc in tasks_spec:
        task = Task.search([('project_id', '=', project.id), ('name', '=ilike', t_name)], limit=1)
        if not task:
            task = Task.create({
                'name': t_name,
                'project_id': project.id,
                'stage_id': stage_map[s_name].id,
                'allocated_hours': hours,
                'requires_material_check': req_mat,
                'description': desc,
            })
        else:
            if req_mat and not task.requires_material_check:
                task.requires_material_check = True

        # Tambahkan kebutuhan material default pada tugas Inverter & PV Module Logistics
        if t_name == 'Inverter & PV Module Logistics' and not task.material_line_ids:
            MatLine.create([
                {'task_id': task.id, 'product_id': product_map['PV-550'].id, 'required_qty': 910.0},
                {'task_id': task.id, 'product_id': product_map['INV-500'].id, 'required_qty': 1.0},
            ])
