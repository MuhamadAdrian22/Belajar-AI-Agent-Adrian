"""Database terenkripsi (SQLCipher bila tersedia). Semua akses butuh sesi yang tidak terkunci."""
import re
import threading
import uuid
from datetime import datetime

from keamanan_muhamadadrian import ErrorTerkunci

try:
    from sqlcipher3 import dbapi2 as _db
    SQLCIPHER = True
except ImportError:  # cadangan: SQLite biasa (andalkan enkripsi volume VeraCrypt/BitLocker)
    import sqlite3 as _db
    SQLCIPHER = False

SKEMA = {
    "conversations": [
        "CREATE TABLE IF NOT EXISTS percakapan (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "waktu TEXT NOT NULL, sesi TEXT, peran TEXT NOT NULL, isi TEXT NOT NULL)"],
    "memory": [
        "CREATE TABLE IF NOT EXISTS ingatan (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "waktu TEXT NOT NULL, jenis TEXT NOT NULL, isi TEXT NOT NULL)"],
    "knowledge": [
        "CREATE TABLE IF NOT EXISTS pengetahuan (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "waktu TEXT NOT NULL, judul TEXT, sumber TEXT, isi TEXT NOT NULL, "
        "status TEXT NOT NULL DEFAULT 'menunggu')"],
    "vectors": [
        "CREATE TABLE IF NOT EXISTS vektor (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "sumber TEXT, potongan TEXT, embedding BLOB)"],
    "tasks": [
        "CREATE TABLE IF NOT EXISTS tugas (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "waktu TEXT NOT NULL, judul TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'baru')"],
    "audit": [
        "CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "waktu TEXT NOT NULL, aksi TEXT NOT NULL, detail TEXT)"],
}


def sekarang() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ManajerDB:
    def __init__(self, jalur, sesi):
        self.jalur = jalur
        self.sesi = sesi
        self.id_sesi = uuid.uuid4().hex[:8]
        self._koneksi = {}
        self._lock = threading.RLock()

    def _ambil(self, nama):
        with self._lock:
            kunci_hex = self.sesi.kunci_hex()  # melempar ErrorTerkunci bila terkunci
            if nama not in self._koneksi:
                conn = _db.connect(str(self.jalur.db(nama)), check_same_thread=False)
                if SQLCIPHER:
                    conn.execute(f"PRAGMA key=\"x'{kunci_hex}'\"")
                conn.execute("SELECT count(*) FROM sqlite_master")  # memvalidasi kunci
                self._koneksi[nama] = conn
            return self._koneksi[nama]

    def _exec(self, nama, sql, params=(), ambil=False):
        with self._lock:
            conn = self._ambil(nama)
            cur = conn.execute(sql, params)
            hasil = cur.fetchall() if ambil else None
            conn.commit()
            return hasil

    def inisialisasi(self):
        for nama, daftar in SKEMA.items():
            for sql in daftar:
                self._exec(nama, sql)

    def tutup_semua(self):
        with self._lock:
            for c in self._koneksi.values():
                try:
                    c.close()
                except Exception:
                    pass
            self._koneksi.clear()

    # ---- percakapan ----
    def simpan_pesan(self, peran, isi):
        self._exec("conversations",
                   "INSERT INTO percakapan (waktu, sesi, peran, isi) VALUES (?,?,?,?)",
                   (sekarang(), self.id_sesi, peran, isi))

    def riwayat(self, n=10):
        baris = self._exec("conversations",
                           "SELECT peran, isi FROM percakapan WHERE sesi=? ORDER BY id DESC LIMIT ?",
                           (self.id_sesi, n), True)
        return [{"role": p, "content": i} for p, i in reversed(baris)]

    # ---- memori ----
    def simpan_ingatan(self, jenis, isi):
        self._exec("memory", "INSERT INTO ingatan (waktu, jenis, isi) VALUES (?,?,?)",
                   (sekarang(), jenis, isi))

    def daftar_ingatan(self, n=20):
        return self._exec("memory", "SELECT id, waktu, isi FROM ingatan ORDER BY id DESC LIMIT ?",
                          (n,), True)

    def daftar_pengetahuan_menunggu(self, n=20):
        return self._exec(
            "knowledge",
            "SELECT id, waktu, judul, sumber FROM pengetahuan "
            "WHERE status='menunggu' ORDER BY id DESC LIMIT ?",
            (n,), True
        )

    def ubah_status_pengetahuan(self, id_pengetahuan, status):
        if status not in ("disetujui", "ditolak"):
            raise ValueError("Status pengetahuan tidak valid.")

        ada = self._exec(
            "knowledge",
            "SELECT id FROM pengetahuan WHERE id=? AND status='menunggu'",
            (id_pengetahuan,), True
        )

        if not ada:
            return False

        self._exec(
            "knowledge",
            "UPDATE pengetahuan SET status=? WHERE id=?",
            (status, id_pengetahuan)
        )
        return True

    def cari_ingatan(self, kueri, n=5):
        """Pencarian kata kunci sederhana (pencarian vektor menyusul di langkah 3)."""
        kata = [k for k in re.findall(r"\w+", kueri.lower()) if len(k) > 3][:6]
        hasil, terlihat = [], set()
        for k in kata:
            pola = f"%{k}%"
            for (isi,) in self._exec(
                    "memory", "SELECT isi FROM ingatan WHERE lower(isi) LIKE ? ORDER BY id DESC LIMIT ?",
                    (pola, n), True):
                if isi not in terlihat:
                    terlihat.add(isi)
                    hasil.append(f"[ingatan] {isi[:500]}")
            for judul, isi in self._exec(
                    "knowledge",
                    "SELECT judul, isi FROM pengetahuan WHERE status='disetujui' "
                    "AND (lower(isi) LIKE ? OR lower(judul) LIKE ?) ORDER BY id DESC LIMIT ?",
                    (pola, pola, n), True):
                if isi not in terlihat:
                    terlihat.add(isi)
                    hasil.append(f"[pengetahuan: {judul}] {isi[:500]}")
        return hasil[:n]

    # ---- audit ----
    def catat_audit(self, aksi, detail=""):
        self._exec("audit", "INSERT INTO audit (waktu, aksi, detail) VALUES (?,?,?)",
                   (sekarang(), aksi, detail))
