"""Agent Adrian - program utama.

Pertama kali : python utama_muhamadadrian.py --setup
Seterusnya   : python utama_muhamadadrian.py
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import konfigurasi_muhamadadrian as cfg
from ai_engine_muhamadadrian import ErrorAI, bangun_pesan, muat_config, tanya
from basisdata_muhamadadrian import SQLCIPHER, ManajerDB
from buat_struktur_muhamadadrian import buat_struktur
from keamanan_muhamadadrian import ErrorTerkunci, SesiAman, siapkan_keamanan
from plugin_muhamadadrian import ManajerPlugin
from pembelajaran_muhamadadrian import pelajari_dokumen

BANTUAN = """Perintah:
  /ingat <teks>      simpan ke memori jangka panjang
  /ingatan           tampilkan ingatan terbaru
  /pelajari <path>   pelajari dokumen TXT, PDF, atau DOCX
  /pengetahuan        daftar pengetahuan menunggu
  /setujui <id>        setujui pengetahuan
  /tolak <id>          tolak pengetahuan
  /alat              daftar alat/plugin
  /alat <nama> <arg> jalankan alat
  /offline | /online ganti mode
  /bantuan           tampilkan bantuan
  /keluar            keluar
Selain itu, ketik pesan biasa untuk mengobrol."""


def input_password(prompt: str) -> str:
    """Input Master Password dengan tanda bintang pada Windows CMD/PowerShell."""
    print(prompt, end="", flush=True)
    if os.name == "nt":
        import msvcrt
        karakter = []
        while True:
            ch = msvcrt.getwch()
            if ch in ("\r", "\n"):
                print()
                return "".join(karakter)
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch == "\b":
                if karakter:
                    karakter.pop()
                    print("\b \b", end="", flush=True)
            elif ch not in ("\x00", "\xe0"):
                karakter.append(ch)
                print("*", end="", flush=True)
    # Fallback untuk sistem non-Windows.
    import getpass
    return getpass.getpass("")


def setup(jalur) -> int:
    try:
        dibuat = buat_struktur(jalur)
    except FileNotFoundError as e:
        print(e)
        return 1
    print(f"Struktur folder siap di {jalur.akar} ({len(dibuat)} item baru).")
    if jalur.verifier.exists():
        print("Master Password sudah pernah dibuat. Setup selesai.")
        return 0
    print("\nBuat Master Password (minimal 10 karakter). JANGAN sampai lupa: tidak ada cara memulihkannya.")
    while True:
        p1 = input_password("Master Password : ")
        p2 = input_password("Ulangi          : ")
        if len(p1) < 10:
            print("Terlalu pendek, minimal 10 karakter.")
        elif p1 != p2:
            print("Tidak sama, ulangi.")
        else:
            break
    siapkan_keamanan(jalur, p1)
    print("Keamanan siap. Jalankan aplikasi tanpa --setup.")
    return 0


def login(sesi, batas: int) -> bool:
    for i in range(1, batas + 1):
        if not sesi.drive_terpasang():
            print("Lokasi penyimpanan tidak dapat diakses.")
            return False
        if sesi.buka(input_password("Master Password : ")):
            return True
        print(f"Password salah atau penyimpanan tidak sesuai ({i}/{batas}).")
        time.sleep(min(2 * i, 10))
    return False


def autentikasi_ulang(sesi, batas: int) -> bool:
    print("\n*** APLIKASI TERKUNCI *** Akses AI ke data dihentikan.")
    print("Pastikan folder penyimpanan tersedia, lalu masukkan Master Password (Ctrl+C untuk keluar).")
    try:
        while not sesi.drive_terpasang():
            time.sleep(1)
        return login(sesi, batas)
    except KeyboardInterrupt:
        return False


def jalankan(jalur) -> int:
    if not jalur.identitas.exists() or not jalur.verifier.exists():
        print(f"Penyimpanan Agent Adrian tidak ditemukan di {jalur.akar} atau belum disetup.")
        print("Jalankan dengan --setup untuk menyiapkan penyimpanan pertama kali.")
        return 1

    app = json.loads(jalur.app_cfg.read_text(encoding="utf-8"))
    pref = json.loads(jalur.pref.read_text(encoding="utf-8"))
    batas = app["batas_gagal_login"]

    sesi = SesiAman(jalur, app["interval_pengawas_detik"])
    if not login(sesi, batas):
        print("Akses ditolak.")
        return 1

    db = ManajerDB(jalur, sesi)
    def saat_terkunci(alasan):
        db.tutup_semua()
        if alasan != "keluar normal":
            print(f"\n*** TERKUNCI: {alasan}. Tekan Enter untuk autentikasi ulang. ***")

    sesi.saat_kunci(saat_terkunci)
    db.inisialisasi()
    sesi.mulai_pengawas()

    plugin = ManajerPlugin(jalur, db)
    plugin.muat()
    status = {"offline": bool(pref.get("mode_offline_default", True))}

    print(f"\nAgent Adrian v{cfg.VERSI} - Think, Learn, Remember, Protect")
    if not SQLCIPHER:
        print("PERINGATAN: SQLCipher tidak terpasang. Database belum terenkripsi di level file;"
              " aktifkan BitLocker pada drive C: untuk perlindungan tambahan.")
    print(f"Mode: {'OFFLINE' if status['offline'] else 'ONLINE'} | Ketik /bantuan untuk perintah.")
    for g in plugin.gagal:
        print("Plugin gagal dimuat:", g)

    def pastikan_terbuka() -> bool:
        if not sesi.terkunci:
            return True
        if not autentikasi_ulang(sesi, batas):
            return False
        db.inisialisasi()
        print("Terbuka kembali.")
        return True

    while True:
        if not pastikan_terbuka():
            break
        try:
            baris = input("\nAdrian > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not pastikan_terbuka():
            break
        if sesi.terkunci or not baris:
            continue
        try:
            if baris.startswith("/"):
                perintah, _, arg = baris.partition(" ")
                arg = arg.strip()
                if perintah == "/keluar":
                    break
                elif perintah == "/bantuan":
                    print(BANTUAN)
                elif perintah == "/ingat":
                    if arg:
                        db.simpan_ingatan("long_term", arg)
                        print("Tersimpan di memori jangka panjang.")
                    else:
                        print("Contoh: /ingat Saya kuliah di Universitas Pamulang")
                elif perintah == "/ingatan":
                    for i, w, isi in db.daftar_ingatan():
                        print(f"#{i} [{w}] {isi}")
                elif perintah == "/pelajari":
                    if not arg:
                        print('Contoh: /pelajari "C:/Agent_Adrian_C/STORAGE/DOCUMENTS/TXT/uji_pembelajaran.txt"')
                    else:
                        lokasi = arg.strip()
                        if len(lokasi) >= 2 and lokasi[0] == lokasi[-1] and lokasi[0] in ("'", '"'):
                            lokasi = lokasi[1:-1]
                        print(pelajari_dokumen(db, lokasi))
                elif perintah == "/pengetahuan":
                    daftar = db.daftar_pengetahuan_menunggu()
                    if not daftar:
                        print("Tidak ada pengetahuan yang menunggu pemeriksaan.")
                    else:
                        for identitas, waktu, judul, sumber in daftar:
                            print(f"ID: {identitas} | {judul}")
                            print(f"Waktu: {waktu} | Sumber: {sumber}")

                elif perintah in ("/setujui", "/tolak"):
                    try:
                        identitas = int(arg)
                        status = "disetujui" if perintah == "/setujui" else "ditolak"
                        berhasil = db.ubah_status_pengetahuan(identitas, status)
                        if berhasil:
                            print(f"Pengetahuan ID {identitas} berhasil {status}.")
                        else:
                            print("ID tidak ditemukan atau statusnya bukan menunggu.")
                    except ValueError:
                        print("Masukkan ID angka. Contoh: /setujui 1")

                elif perintah == "/offline":
                    status["offline"] = True
                    print("Mode OFFLINE: alat berinternet dimatikan.")
                elif perintah == "/online":
                    status["offline"] = False
                    print("Mode ONLINE: alat berinternet boleh dipakai.")
                elif perintah == "/alat":
                    if not arg:
                        for n, d, net in plugin.daftar():
                            print(f"- {n}: {d} {'(butuh internet)' if net else ''}")
                    else:
                        nama_alat, _, arg_alat = arg.partition(" ")
                        print(plugin.jalankan(nama_alat, arg_alat.strip(), status["offline"]))
                else:
                    print("Perintah tidak dikenal. Ketik /bantuan.")
            else:
                db.simpan_pesan("user", baris)
                konteks = db.cari_ingatan(baris)
                pesan = bangun_pesan(db.riwayat(app["riwayat_pesan_dikirim"]), konteks, status["offline"])
                try:
                    jawaban = tanya(muat_config(jalur), pesan)
                except ErrorAI as e:
                    print("AI:", e)
                    continue
                db.simpan_pesan("assistant", jawaban)
                print("\nAgent Adrian >", jawaban)
        except ErrorTerkunci:
            continue  # putaran berikutnya memicu autentikasi ulang
        except Exception as e:
            if sesi.terkunci:
                continue
            import traceback
            traceback.print_exc()
            print("Terjadi kesalahan:", e)

    sesi.berhenti()
    db.tutup_semua()
    sesi.kunci("keluar normal")
    print("Sampai jumpa.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Agent Adrian - Personal Private AI Agent")
    ap.add_argument("--setup", action="store_true", help="setup pertama kali (buat folder + Master Password)")
    args = ap.parse_args()
    jalur = cfg.Jalur()
    return setup(jalur) if args.setup else jalankan(jalur)


if __name__ == "__main__":
    sys.exit(main())

