"""Dashboard desktop Agent Adrian - antarmuka Tkinter untuk proyek lokal."""
import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

import konfigurasi_muhamadadrian as cfg
from ai_engine_muhamadadrian import ErrorAI, bangun_pesan, muat_config, tanya
from basisdata_muhamadadrian import SQLCIPHER, ManajerDB
from keamanan_muhamadadrian import SesiAman, ErrorTerkunci
from plugin_muhamadadrian import ManajerPlugin

BG = "#0b1220"
PANEL = "#111c2e"
PANEL2 = "#17243a"
TEXT = "#e8eef8"
MUTED = "#93a4bd"
ACCENT = "#58a6ff"
GREEN = "#42c98a"


class DashboardAgent:
    def __init__(self, root):
        self.root = root
        self.root.title("Agent Adrian | Personal AI")
        self.root.geometry("1080x720")
        self.root.minsize(800, 560)
        self.root.configure(bg=BG)
        self.jalur = cfg.Jalur()
        self.sesi = None
        self.db = None
        self.plugin = None
        self.status = {"offline": True}
        self.sibuk = False
        self._bangun_login()

    def _bangun_login(self):
        if not self.jalur.identitas.exists() or not self.jalur.verifier.exists():
            messagebox.showerror("Penyimpanan belum siap", f"Penyimpanan tidak ditemukan di:\n{self.jalur.akar}\n\nJalankan setup terlebih dahulu.")
            self.root.destroy()
            return
        for percobaan in range(5):
            password = simpledialog.askstring("Keamanan Agent Adrian", "Masukkan Master Password:", show="*", parent=self.root)
            if password is None:
                self.root.destroy()
                return
            self.sesi = SesiAman(self.jalur, 1.0)
            if self.sesi.buka(password):
                break
            messagebox.showwarning("Login gagal", f"Master Password salah ({percobaan + 1}/5).")
        else:
            self.root.destroy()
            return

        app = json.loads(self.jalur.app_cfg.read_text(encoding="utf-8"))
        pref = json.loads(self.jalur.pref.read_text(encoding="utf-8"))
        self.status["offline"] = bool(pref.get("mode_offline_default", True))
        self.db = ManajerDB(self.jalur, self.sesi)
        self.db.inisialisasi()
        self.plugin = ManajerPlugin(self.jalur, self.db)
        self.plugin.muat()
        self.sesi.saat_kunci(self._saat_sesi_terkunci)
        self.sesi.mulai_pengawas()
        self._bangun_ui()
        self._tambah_pesan("assistant", "Halo Adrian! Saya Agent Adrian. Dashboard sudah siap. Silakan mulai percakapan.")
        if not SQLCIPHER:
            self._status("Database belum terenkripsi di level file (SQLCipher belum terpasang).")

    def _bangun_ui(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)
        side = tk.Frame(shell, bg=PANEL, width=235)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="AGENT ADRIAN", bg=PANEL, fg=TEXT, font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=20, pady=(24, 2))
        tk.Label(side, text="THINK • LEARN • REMEMBER • PROTECT", bg=PANEL, fg=MUTED, font=("Segoe UI", 7)).pack(anchor="w", padx=20, pady=(0, 25))
        self._side_button(side, "＋  Percakapan baru", self._chat_baru)
        self._side_button(side, "◷  Ingatan tersimpan", self._lihat_ingatan)
        self._side_button(side, "▣  Daftar alat", self._lihat_alat)
        self._side_button(side, "⇄  Ganti mode Online/Offline", self._ganti_mode)
        tk.Frame(side, bg="#26364e", height=1).pack(fill="x", padx=18, pady=22)
        tk.Label(side, text="STATUS SISTEM", bg=PANEL, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20)
        self.mode_label = tk.Label(side, text="● OFFLINE", bg=PANEL, fg=GREEN, font=("Segoe UI", 10, "bold"))
        self.mode_label.pack(anchor="w", padx=20, pady=(8, 3))
        tk.Label(side, text="Penyimpanan lokal C:\\", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=20)
        tk.Label(side, text="Adrian • Pemilik", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(side="bottom", anchor="w", padx=20, pady=20)

        main = tk.Frame(shell, bg=BG)
        main.pack(side="left", fill="both", expand=True)
        top = tk.Frame(main, bg=BG)
        top.pack(fill="x", padx=28, pady=(22, 12))
        tk.Label(top, text="Asisten Pribadi", bg=BG, fg=TEXT, font=("Segoe UI", 19, "bold")).pack(anchor="w")
        tk.Label(top, text="Ruang kerja pribadi Agent Adrian", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

        self.chat = tk.Text(main, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="word", padx=20, pady=18, font=("Segoe UI", 10), state="disabled")
        self.chat.pack(fill="both", expand=True, padx=25, pady=(8, 12))
        self.chat.tag_configure("user", foreground="#8bc5ff", font=("Segoe UI", 10, "bold"), spacing1=12)
        self.chat.tag_configure("assistant", foreground="#75e0ad", font=("Segoe UI", 10, "bold"), spacing1=12)
        self.chat.tag_configure("body", foreground=TEXT, lmargin1=8, lmargin2=8, spacing3=10)
        self.chat.tag_configure("system", foreground=MUTED, font=("Segoe UI", 9, "italic"), spacing1=8, spacing3=8)

        bottom = tk.Frame(main, bg=BG)
        bottom.pack(fill="x", padx=25, pady=(0, 20))
        self.entry = tk.Entry(bottom, bg=PANEL2, fg=TEXT, insertbackground=TEXT, relief="flat", font=("Segoe UI", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=13, padx=(0, 10))
        self.entry.bind("<Return>", lambda _e: self._kirim())
        self.send_btn = tk.Button(bottom, text="Kirim  ➤", command=self._kirim, bg=ACCENT, fg="#071426", activebackground="#83bdff", relief="flat", padx=22, pady=11, font=("Segoe UI", 10, "bold"), cursor="hand2")
        self.send_btn.pack(side="right")
        self.root.protocol("WM_DELETE_WINDOW", self._tutup)
        self.entry.focus_set()

    def _side_button(self, parent, text, command):
        tk.Button(parent, text=text, command=command, anchor="w", bg=PANEL, fg=TEXT, activebackground=PANEL2, activeforeground=TEXT, relief="flat", padx=20, pady=12, font=("Segoe UI", 10), cursor="hand2").pack(fill="x")

    def _status(self, text):
        self._tambah_pesan("system", text)

    def _tambah_pesan(self, role, text):
        if not hasattr(self, "chat"):
            return
        self.chat.configure(state="normal")
        if role == "user":
            self.chat.insert("end", "ADRIAN\n", "user")
            self.chat.insert("end", text + "\n\n", "body")
        elif role == "assistant":
            self.chat.insert("end", "AGENT ADRIAN\n", "assistant")
            self.chat.insert("end", text + "\n\n", "body")
        else:
            self.chat.insert("end", text + "\n", "system")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _kirim(self):
        if self.sibuk or not self.sesi or self.sesi.terkunci:
            return
        teks = self.entry.get().strip()
        if not teks:
            return
        self.entry.delete(0, "end")
        self._tambah_pesan("user", teks)
        if teks.startswith("/"):
            self._perintah(teks)
            return
        try:
            self.db.simpan_pesan("user", teks)
            konteks = self.db.cari_ingatan(teks)
            pesan = bangun_pesan(self.db.riwayat(10), konteks, self.status["offline"])
        except Exception as e:
            self._status(f"Tidak dapat mengakses data: {e}")
            return
        self.sibuk = True
        self.send_btn.configure(state="disabled", text="Memproses…")
        self._status("Agent Adrian sedang berpikir…")
        threading.Thread(target=self._proses_ai, args=(pesan,), daemon=True).start()

    def _proses_ai(self, pesan):
        try:
            jawaban = tanya(muat_config(self.jalur), pesan)
            self.root.after(0, self._jawaban_ai, jawaban, None)
        except Exception as e:
            self.root.after(0, self._jawaban_ai, None, str(e))

    def _jawaban_ai(self, jawaban, error):
        self.sibuk = False
        self.send_btn.configure(state="normal", text="Kirim  ➤")
        if error:
            self._status("AI: " + error)
            return
        try:
            self.db.simpan_pesan("assistant", jawaban)
            self._tambah_pesan("assistant", jawaban)
        except ErrorTerkunci:
            self._status("Sesi terkunci. Tutup dan buka kembali dashboard untuk login ulang.")

    def _perintah(self, teks):
        perintah, _, arg = teks.partition(" ")
        arg = arg.strip()
        if perintah == "/ingat":
            if arg:
                self.db.simpan_ingatan("long_term", arg)
                self._status("Berhasil disimpan ke ingatan jangka panjang.")
            else:
                self._status("Contoh: /ingat Saya kuliah di Universitas Pamulang")
        elif perintah == "/ingatan":
            self._lihat_ingatan()
        elif perintah == "/offline":
            self.status["offline"] = True
            self._perbarui_mode(); self._status("Mode OFFLINE aktif.")
        elif perintah == "/online":
            self.status["offline"] = False
            self._perbarui_mode(); self._status("Mode ONLINE aktif. Plugin internet tetap mengikuti izin masing-masing.")
        elif perintah == "/alat":
            self._lihat_alat()
        elif perintah == "/bantuan":
            self._status("Perintah: /ingat <teks>, /ingatan, /alat, /offline, /online, /bantuan. Gunakan tombol di sisi kiri untuk membuka fitur.")
        elif perintah == "/keluar":
            self._tutup()
        else:
            self._status("Perintah tidak dikenal. Ketik /bantuan.")

    def _perbarui_mode(self):
        mode = "OFFLINE" if self.status["offline"] else "ONLINE"
        self.mode_label.configure(text="● " + mode, fg=GREEN if self.status["offline"] else ACCENT)

    def _ganti_mode(self):
        self.status["offline"] = not self.status["offline"]
        self._perbarui_mode()
        self._status("Mode " + ("OFFLINE" if self.status["offline"] else "ONLINE") + " aktif.")

    def _chat_baru(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._tambah_pesan("assistant", "Percakapan baru dimulai. Apa yang ingin kamu bahas?")

    def _lihat_ingatan(self):
        win = tk.Toplevel(self.root)
        win.title("Ingatan Agent Adrian")
        win.geometry("650x440")
        win.configure(bg=BG)
        tk.Label(win, text="Ingatan tersimpan", bg=BG, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=18, pady=15)
        box = tk.Text(win, bg=PANEL, fg=TEXT, relief="flat", wrap="word", padx=14, pady=12, font=("Segoe UI", 10))
        box.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        rows = self.db.daftar_ingatan(50)
        if not rows:
            box.insert("end", "Belum ada ingatan tersimpan.\nGunakan /ingat <teks> untuk menyimpan informasi.")
        else:
            for ident, waktu, isi in rows:
                box.insert("end", f"#{ident}  •  {waktu}\n{isi}\n\n")
        box.configure(state="disabled")

    def _lihat_alat(self):
        daftar = self.plugin.daftar()
        if not daftar:
            self._status("Belum ada plugin/alat yang tersedia.")
            return
        isi = "\n".join(f"• {n}: {d}" + (" (butuh internet)" if net else "") for n, d, net in daftar)
        messagebox.showinfo("Daftar alat Agent Adrian", isi, parent=self.root)

    def _saat_sesi_terkunci(self, alasan):
        try:
            self.db.tutup_semua()
        except Exception:
            pass
        self.root.after(0, lambda: self._status("Sesi dikunci: " + alasan + ". Tutup dan buka kembali dashboard untuk login ulang."))

    def _tutup(self):
        try:
            if self.sesi:
                self.sesi.berhenti()
                self.sesi.kunci("keluar normal")
            if self.db:
                self.db.tutup_semua()
        finally:
            self.root.destroy()


def main():
    root = tk.Tk()
    DashboardAgent(root)
    root.mainloop()


if __name__ == "__main__":
    main()
