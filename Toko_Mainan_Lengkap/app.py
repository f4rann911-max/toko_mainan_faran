from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ganti-dengan-secret-key-anda"
DB_NAME = "database.db"


def koneksi():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def buat_database():
    conn = koneksi()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS mainan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            kategori TEXT NOT NULL,
            harga INTEGER NOT NULL,
            stok INTEGER NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pelanggan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            alamat TEXT,
            no_hp TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transaksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pelanggan_id INTEGER,
            mainan_id INTEGER NOT NULL,
            jumlah INTEGER NOT NULL,
            total INTEGER NOT NULL,
            tanggal TEXT NOT NULL,
            pembeli TEXT
        )
    """)

    # Akun awal untuk mencoba aplikasi
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
        ("admin", "admin123", "admin")
    )
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password, role) VALUES (?, ?, ?)",
        ("user", "user123", "user")
    )

    # Menambahkan data mainan awal jika tabel masih kosong
    cek_mainan = conn.execute(
        "SELECT COUNT(*) FROM mainan"
    ).fetchone()[0]

    if cek_mainan == 0:
        data_mainan = [
            ("Boneka Ada Wong", "Action Figure", 150000, 50),
            ("Boneka Asa Enami", "Action Figure", 120000, 40),
            ("Boneka Hinata Hiuga", "Action Figure", 135000, 30),
            ("Boneka Olivia Rodrigo", "Action Figure", 175000, 20)
        ]

        conn.executemany(
            "INSERT INTO mainan (nama, kategori, harga, stok) VALUES (?, ?, ?, ?)",
            data_mainan
        )

    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Silakan login terlebih dahulu.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Halaman ini hanya dapat diakses Admin.", "error")
            return redirect(url_for("katalog"))
        return f(*args, **kwargs)
    return decorated


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        conn = koneksi()
        akun = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()
        conn.close()

        if akun:
            session["user"] = akun["username"]
            session["role"] = akun["role"]
            flash("Login berhasil. Selamat datang!", "success")
            if akun["role"] == "admin":
                return redirect(url_for("dashboard"))
            return redirect(url_for("katalog"))

        flash("Username atau password salah.", "error")
    return render_template("login.html")


@app.route("/daftar", methods=["GET", "POST"])
def daftar():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        if not username or not password:
            flash("Username dan password wajib diisi.", "error")
        else:
            conn = koneksi()
            try:
                conn.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, 'user')",
                    (username, password)
                )
                conn.commit()
                flash("Pendaftaran berhasil. Silakan login.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Username sudah digunakan.", "error")
            finally:
                conn.close()
    return render_template("daftar.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@admin_required
def dashboard():
    conn = koneksi()
    mainan = conn.execute("SELECT COUNT(*) FROM mainan").fetchone()[0]
    pelanggan = conn.execute("SELECT COUNT(*) FROM pelanggan").fetchone()[0]
    transaksi = conn.execute("SELECT COUNT(*) FROM transaksi").fetchone()[0]
    penjualan = conn.execute("SELECT COALESCE(SUM(total), 0) FROM transaksi").fetchone()[0]
    conn.close()
    return render_template("dashboard.html", mainan=mainan, pelanggan=pelanggan,
                           transaksi=transaksi, penjualan=penjualan)


@app.route("/katalog")
@login_required
def katalog():
    conn = koneksi()
    data = conn.execute("SELECT * FROM mainan ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("katalog.html", data=data)


@app.route("/mainan")
@admin_required
def data_mainan():
    conn = koneksi()
    data = conn.execute("SELECT * FROM mainan ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("mainan.html", data=data)


@app.route("/mainan/tambah", methods=["GET", "POST"])
@admin_required
def tambah_mainan():
    if request.method == "POST":
        nama = request.form["nama"].strip()
        kategori = request.form["kategori"].strip()
        harga = int(request.form["harga"])
        stok = int(request.form["stok"])
        conn = koneksi()
        conn.execute("INSERT INTO mainan (nama, kategori, harga, stok) VALUES (?, ?, ?, ?)",
                     (nama, kategori, harga, stok))
        conn.commit()
        conn.close()
        flash("Mainan berhasil ditambahkan.", "success")
        return redirect(url_for("data_mainan"))
    return render_template("form_mainan.html", judul="Tambah Mainan", data=None)


@app.route("/mainan/edit/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_mainan(id):
    conn = koneksi()
    data = conn.execute("SELECT * FROM mainan WHERE id=?", (id,)).fetchone()
    if not data:
        conn.close()
        flash("Data mainan tidak ditemukan.", "error")
        return redirect(url_for("data_mainan"))
    if request.method == "POST":
        conn.execute(
            "UPDATE mainan SET nama=?, kategori=?, harga=?, stok=? WHERE id=?",
            (request.form["nama"].strip(), request.form["kategori"].strip(),
             int(request.form["harga"]), int(request.form["stok"]), id)
        )
        conn.commit()
        conn.close()
        flash("Data mainan berhasil diperbarui.", "success")
        return redirect(url_for("data_mainan"))
    conn.close()
    return render_template("form_mainan.html", judul="Edit Mainan", data=data)


@app.route("/mainan/hapus/<int:id>")
@admin_required
def hapus_mainan(id):
    conn = koneksi()
    conn.execute("DELETE FROM mainan WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash("Data mainan berhasil dihapus.", "success")
    return redirect(url_for("data_mainan"))


@app.route("/pelanggan")
@admin_required
def data_pelanggan():
    conn = koneksi()
    data = conn.execute("SELECT * FROM pelanggan ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("pelanggan.html", data=data)


@app.route("/pelanggan/tambah", methods=["GET", "POST"])
@admin_required
def tambah_pelanggan():
    if request.method == "POST":
        conn = koneksi()
        conn.execute("INSERT INTO pelanggan (nama, alamat, no_hp) VALUES (?, ?, ?)",
                     (request.form["nama"].strip(), request.form["alamat"].strip(),
                      request.form["no_hp"].strip()))
        conn.commit()
        conn.close()
        flash("Pelanggan berhasil ditambahkan.", "success")
        return redirect(url_for("data_pelanggan"))
    return render_template("form_pelanggan.html")


@app.route("/pelanggan/hapus/<int:id>")
@admin_required
def hapus_pelanggan(id):
    conn = koneksi()
    conn.execute("DELETE FROM pelanggan WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash("Pelanggan berhasil dihapus.", "success")
    return redirect(url_for("data_pelanggan"))


@app.route("/transaksi")
@admin_required
def data_transaksi():
    conn = koneksi()
    data = conn.execute("""
        SELECT transaksi.*, mainan.nama AS nama_mainan
        FROM transaksi LEFT JOIN mainan ON transaksi.mainan_id = mainan.id
        ORDER BY transaksi.id DESC
    """).fetchall()
    conn.close()
    return render_template("transaksi.html", data=data)


@app.route("/transaksi/tambah", methods=["GET", "POST"])
@admin_required
def tambah_transaksi():
    conn = koneksi()
    mainan = conn.execute("SELECT * FROM mainan WHERE stok > 0").fetchall()
    pelanggan = conn.execute("SELECT * FROM pelanggan").fetchall()
    if request.method == "POST":
        mainan_id = int(request.form["mainan_id"])
        jumlah = int(request.form["jumlah"])
        item = conn.execute("SELECT * FROM mainan WHERE id=?", (mainan_id,)).fetchone()
        if not item or jumlah < 1 or jumlah > item["stok"]:
            flash("Stok tidak cukup atau jumlah tidak valid.", "error")
            conn.close()
            return redirect(url_for("tambah_transaksi"))
        total = item["harga"] * jumlah
        conn.execute("UPDATE mainan SET stok=stok-? WHERE id=?", (jumlah, mainan_id))
        conn.execute("""
            INSERT INTO transaksi (pelanggan_id, mainan_id, jumlah, total, tanggal, pembeli)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (request.form.get("pelanggan_id") or None, mainan_id, jumlah, total,
              datetime.now().strftime("%Y-%m-%d %H:%M"), session["user"]))
        conn.commit()
        conn.close()
        flash("Transaksi berhasil disimpan.", "success")
        return redirect(url_for("data_transaksi"))
    conn.close()
    return render_template("form_transaksi.html", mainan=mainan, pelanggan=pelanggan)


@app.route("/beli/<int:id>", methods=["POST"])
@login_required
def beli(id):
    jumlah = int(request.form.get("jumlah", 1))
    conn = koneksi()
    item = conn.execute("SELECT * FROM mainan WHERE id=?", (id,)).fetchone()
    if not item or jumlah < 1 or jumlah > item["stok"]:
        flash("Stok tidak cukup atau jumlah tidak valid.", "error")
    else:
        total = item["harga"] * jumlah
        conn.execute("UPDATE mainan SET stok=stok-? WHERE id=?", (jumlah, id))
        conn.execute("""
            INSERT INTO transaksi (pelanggan_id, mainan_id, jumlah, total, tanggal, pembeli)
            VALUES (NULL, ?, ?, ?, ?, ?)
        """, (id, jumlah, total, datetime.now().strftime("%Y-%m-%d %H:%M"), session["user"]))
        conn.commit()
        flash("Pesanan berhasil dibuat. Silakan hubungi admin untuk konfirmasi pembayaran.", "success")
    conn.close()
    return redirect(url_for("katalog"))


@app.route("/laporan")
@admin_required
def laporan():
    conn = koneksi()
    data = conn.execute("""
        SELECT transaksi.*, mainan.nama AS nama_mainan
        FROM transaksi LEFT JOIN mainan ON transaksi.mainan_id = mainan.id
        ORDER BY transaksi.id DESC
    """).fetchall()
    total = conn.execute("SELECT COALESCE(SUM(total), 0) FROM transaksi").fetchone()[0]
    conn.close()
    return render_template("laporan.html", data=data, total=total)


if __name__ == "__main__":
    buat_database()
    app.run(debug=True)
