"""Sistem plugin sederhana. Plugin = file Python di TOOLS/plugins dengan META dan fungsi jalankan(argumen).

PENTING: izin di META bersifat deklaratif (dipakai untuk memblokir plugin berinternet saat mode offline),
BUKAN sandbox. Plugin tetap kode Python biasa; hanya pasang plugin yang sudah kamu periksa.
"""
import importlib.util

import konfigurasi_muhamadadrian as cfg


class ManajerPlugin:
    def __init__(self, jalur, db):
        self.jalur = jalur
        self.db = db
        self.plugin = {}
        self.gagal = []

    def muat(self):
        self.plugin.clear()
        self.gagal.clear()
        for f in sorted(self.jalur.plugins.glob(f"*{cfg.AKHIRAN}.py")):
            try:
                spec = importlib.util.spec_from_file_location(f"plugin_{f.stem}", f)
                modul = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(modul)
                meta = dict(modul.META)
                meta.setdefault("butuh_internet", False)
                self.plugin[meta["nama"]] = (meta, modul.jalankan)
            except Exception as e:
                self.gagal.append(f"{f.name}: {e}")

    def daftar(self):
        return [(m["nama"], m.get("deskripsi", ""), m["butuh_internet"]) for m, _ in self.plugin.values()]

    def jalankan(self, nama: str, argumen: str, offline: bool) -> str:
        if nama not in self.plugin:
            return f"Alat '{nama}' tidak ditemukan."
        meta, fungsi = self.plugin[nama]
        if offline and meta["butuh_internet"]:
            self.db.catat_audit("alat_ditolak", f"{nama}: mode offline")
            return f"Alat '{nama}' butuh internet dan dimatikan karena mode offline aktif."
        self.db.catat_audit("alat_dipanggil", f"{nama} {argumen}"[:300])
        try:
            return str(fungsi(argumen))
        except Exception as e:
            self.db.catat_audit("alat_error", f"{nama}: {e}"[:300])
            return f"Alat '{nama}' error: {e}"
