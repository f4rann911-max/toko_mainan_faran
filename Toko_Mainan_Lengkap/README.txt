SISTEM INFORMASI TOKO MAINAN - FLASK

CARA MENJALANKAN:
1. Buka folder Toko_Mainan_Lengkap di VS Code.
2. Buka Terminal pada VS Code.
3. Buat virtual environment (opsional):
   python -m venv venv
4. Aktifkan:
   Windows: venv\Scripts\activate
5. Install:
   pip install -r requirements.txt
6. Jalankan:
   python app.py
7. Buka browser:
   http://127.0.0.1:5000

AKUN AWAL:
Admin:
  username: admin
  password: admin123

User:
  username: user
  password: user123

User baru juga dapat membuat akun melalui tautan Daftar pada halaman login.

FITUR ADMIN:
- Dashboard
- Tambah, edit, hapus mainan
- Tambah dan hapus pelanggan
- Input transaksi
- Laporan penjualan

FITUR USER:
- Melihat katalog mainan
- Membeli mainan (stok otomatis berkurang)
- Melihat pesan konfirmasi pesanan

CATATAN:
- Database database.db dibuat otomatis saat aplikasi dijalankan.
- Jika ingin mulai dari database kosong, hentikan aplikasi lalu hapus database.db dan jalankan kembali.
- Ini adalah proyek pembelajaran. Password masih disimpan sederhana (belum di-hash) dan fitur pembayaran belum terhubung ke layanan pembayaran.
