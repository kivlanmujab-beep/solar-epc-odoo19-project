# Solar EPC Project & Logistics Integration

Modul kustom **Odoo 19 Community Edition** (`solar_epc_project_link`, versi `19.0.1.1.0`) untuk menghubungkan tugas proyek EPC dengan pengadaan dan persediaan material. Studi kasus: **Rooftop Solar PV Microgrid 500 kWp** (data simulasi, perusahaan disamarkan).

Proyek akhir mata kuliah Manajemen Proyek, Teknik Informatika, UIN Maulana Malik Ibrahim Malang.

## Latar belakang

Pada proyek PLTS atap, jadwal tugas dan catatan stok material (modul PV 550 Wp, inverter 500 kW, struktur mounting) sering dikelola di spreadsheet terpisah. Akibatnya data diketik ulang, status kedatangan material tidak terlihat di papan tugas, dan tim konstruksi berisiko memulai pekerjaan sebelum material siap. Modul ini menghubungkan modul **Project**, **Timesheets**, **Inventory**, dan **Purchase** dalam satu alur.

## Fitur

- Penghubung tugas proyek dengan dokumen gudang (`stock.picking`, WH/IN dan WH/OUT).
- Daftar kebutuhan material per tugas (`solar.task.material.line`) dengan indikator **Stok Cukup** dan stok On Hand.
- Indikator **Status Kesiapan Material** otomatis: *Tidak Membutuhkan Material*, *Menunggu Stok / Validasi Gudang*, *Material Siap & Tervalidasi*.
- Persetujuan Manajer Proyek: **Ajukan Persetujuan Logistik**, **Setujui Tugas**, **Tolak / Minta Revisi**. Penyetuju dan waktu persetujuan tercatat.
- Tugas bertanda **Wajib Verifikasi Logistik** tidak dapat dipindah ke tahap *Construction* atau *Testing* sebelum disetujui Manajer Proyek.
- Validasi data:
  - kuantitas material harus lebih dari 0 (U-03);
  - Allocated Hours tidak boleh negatif (U-03);
  - durasi timesheet harus lebih dari 0 jam (U-03);
  - barang keluar tidak boleh melebihi stok On Hand (U-03);
  - kode produk unik dan nama tugas unik dalam satu proyek (U-04).
- Pembatasan hak akses berbasis peran (RBAC).

## Peran dan hak akses

| Peran (grup) | Kewenangan utama |
|---|---|
| Solar EPC: Manajer Proyek | Mengelola tugas, menyetujui atau menolak tugas, melihat dan mengelola kebutuhan material |
| Solar EPC: Petugas Pengadaan & Gudang | Mengelola dokumen gudang dan pengadaan, memvalidasi penerimaan/pengeluaran barang |
| Solar EPC: Teknisi Lapangan (Site Engineer) | Melihat dan memperbarui tugas, mengisi timesheet. **Tidak dapat** menghapus tugas, memvalidasi dokumen gudang, atau menyetujui tugas |

## Kebutuhan sistem

- Odoo 19.0 Community Edition
- Modul yang harus terpasang: `base`, `project`, `hr_timesheet`, `stock`, `purchase`
- Lisensi: LGPL-3

## Instalasi

1. Salin folder `solar_epc_project_link/` ke direktori addons Odoo Anda.
2. Tambahkan direktori tersebut ke `addons_path` pada `odoo.conf`, lalu restart layanan Odoo.
3. Masuk ke Odoo, aktifkan **Developer Mode**, buka **Apps** → **Update Apps List**.
4. Cari **Solar EPC Project & Logistics Integration**, lalu klik **Install**.

Atau lewat command line:

```bash
./odoo-bin -c odoo.conf -d <nama_database> -i solar_epc_project_link
```

### Data awal otomatis

Saat modul pertama kali dipasang, `post_init_hook` membuat data berikut bila belum ada (tanpa duplikasi):

- 3 produk: `PV-550` (Modul PV 550 Wp), `INV-500` (Inverter On-Grid 500 kW), `MNT-500` (Mounting Structure Rooftop Set)
- Proyek **Rooftop Solar PV Microgrid 500 kWp** dengan timesheet aktif
- 4 tahap Kanban: Engineering, Procurement, Construction, Testing
- 8 tugas utama dengan total alokasi **500 jam**
- Kebutuhan material pada tugas *Inverter & PV Module Logistics*: 910 unit PV-550 dan 1 unit INV-500

Data lain (pemasok, akun pengguna, dokumen WH/IN, timesheet) tidak dibuat otomatis dan perlu dibuat manual.

### Menetapkan peran

Buka **Settings** → **Users & Companies** → **Users**, pilih pengguna, lalu atur peran pada bagian **Solar EPC** (Manajer Proyek, Petugas Pengadaan & Gudang, atau Teknisi Lapangan). Pengguna yang akan mencatat timesheet harus terhubung ke data **Employee**.

## Struktur repositori

```
solar_epc_project_link/
├── __init__.py                  # import models + post_init_hook
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── project_task.py          # tugas, kebutuhan material, kesiapan, persetujuan
│   └── stock_product.py         # produk, stock.picking, timesheet
├── security/
│   ├── solar_epc_security.xml   # grup peran dan record rule
│   └── ir.model.access.csv
└── views/
    └── project_task_views.xml   # form tugas dan form dokumen gudang
```

## Pengujian

Pengujian fungsional dan hak akses dilakukan pada 16 skenario. Iterasi 1 (v19.0.1.0.0) menemukan dua cacat (sinkronisasi status persetujuan dan kesiapan material setelah retur), yang diperbaiki pada v19.0.1.1.0 sehingga seluruh skenario lulus.

Pengujian dilakukan pada lingkungan lokal (Windows 11, Python 3.11, PostgreSQL 16) dengan data sintetis.

## Demo

Video demonstrasi: <https://drive.google.com/file/d/1hvTZHX8X9svDsVwWJAXoGmUrXESFsUPO/view?usp=sharing>

## Batasan

- Satu proyek simulasi, satu gudang, dan satu lokasi.
- Nama tahap *Construction* dan *Testing* dicocokkan berdasarkan nama; bila diubah, aturan pemindahan tahap tidak berlaku.
- Di luar cakupan: payroll, pajak dan invoicing, pemeliharaan pasca serah terima, pengiriman parsial multi-termin, multi-gudang, kurva-S Earned Value, dan backup terjadwal otomatis.

## Tim

- Fahmi Zaki Darmawan
- Kivlan Mujab Amrallah

Dosen pengampu: Supriyono, M.Kom

## Lisensi

LGPL-3
