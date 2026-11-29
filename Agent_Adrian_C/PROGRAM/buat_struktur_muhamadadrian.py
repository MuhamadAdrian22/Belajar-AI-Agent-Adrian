"""Membuat struktur penyimpanan Agent Adrian di lokasi lokal C:."""
import json
import shutil
from pathlib import Path
import konfigurasi_muhamadadrian as cfg


def _tulis_json_jika_belum_ada(path: Path, isi: dict, dibuat: list):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(isi, indent=2, ensure_ascii=False), encoding="utf-8")
        dibuat.append(str(path))


def buat_struktur(jalur: cfg.Jalur) -> list:
    # Memastikan folder induk penyimpanan tersedia; tidak bergantung pada hard disk eksternal.
    jalur.akar.mkdir(parents=True, exist_ok=True)
    dibuat = []
    for rel in cfg.DAFTAR_FOLDER:
        p = jalur.akar / rel
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            dibuat.append(str(p))
    _tulis_json_jika_belum_ada(jalur.pref, cfg.DEFAULT_PREFERENSI, dibuat)
    _tulis_json_jika_belum_ada(jalur.model_cfg, cfg.DEFAULT_MODEL, dibuat)
    _tulis_json_jika_belum_ada(jalur.app_cfg, cfg.DEFAULT_APP, dibuat)
    sumber = Path(__file__).parent / "contoh_plugin"
    for f in sumber.glob(f"*{cfg.AKHIRAN}.py"):
        tujuan = jalur.plugins / f.name
        if not tujuan.exists():
            shutil.copy2(f, tujuan)
            dibuat.append(str(tujuan))
    return dibuat

if __name__ == "__main__":
    j = cfg.Jalur()
    hasil = buat_struktur(j)
    print(f"Struktur siap di: {j.akar}")
    print(f"{len(hasil)} item baru dibuat.")
