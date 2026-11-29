AGENT ADRIAN - VERSI PENYIMPANAN LOKAL DRIVE C:
================================================

Struktur yang digunakan:
C:\AGENT_ADRIAN\
  PROGRAM\   -> file kode Python (folder ini)
  STORAGE\   -> database, memori, konfigurasi, log, dan dokumen Agent Adrian

PERSIAPAN
1. Ekstrak folder AGENT_ADRIAN ke Drive C: sehingga hasilnya:
   C:\AGENT_ADRIAN\PROGRAM\utama_muhamadadrian.py
2. Pastikan Python 3.10 atau lebih baru sudah terpasang.
3. Buka folder C:\AGENT_ADRIAN\PROGRAM.
4. Klik address bar File Explorer, ketik CMD, lalu Enter.
5. Jalankan:
   python --version

SETUP PERTAMA KALI
Jalankan:
   python utama_muhamadadrian.py --setup

Buat Master Password minimal 10 karakter. Di Windows, karakter password akan
terlihat sebagai tanda bintang (*). Simpan password dengan aman; aplikasi tidak
menyediakan pemulihan jika password hilang.

MENJALANKAN AGENT
Setelah setup berhasil, jalankan:
   python utama_muhamadadrian.py
Atau klik jalankan_muhamadadrian.bat.

AI LOKAL (OPSIONAL)
Agent memakai Ollama di komputer lokal. Instal Ollama, lalu jalankan di CMD:
   ollama pull llama3.2:1b
Pastikan Ollama berjalan. Model AI dapat terasa lambat pada laptop dengan RAM
terbatas. Tanpa Ollama, fitur penyimpanan memori tetap dapat diuji, tetapi chat
AI tidak akan menghasilkan jawaban model.

PERINTAH CHAT
/ingat <teks>  menyimpan memori
/ingatan        melihat memori terbaru
/alat           melihat plugin
/offline        mematikan alat yang membutuhkan internet
/online         mengizinkan alat internet
/bantuan        melihat bantuan
/keluar         keluar

CATATAN PENTING
- Versi ini adalah prototipe awal berbasis terminal, belum merupakan agen otonom
  penuh dan belum memiliki pembacaan PDF/DOCX atau pencarian semantik.
- Master Password diverifikasi menggunakan scrypt. Kunci turunan disiapkan untuk
  SQLCipher jika tersedia.
- Jika SQLCipher tidak terpasang, database memakai SQLite biasa dan TIDAK
  terenkripsi pada level file. Aktifkan BitLocker pada Drive C: dan buat backup.
- Jangan hapus C:\AGENT_ADRIAN\STORAGE setelah setup karena berisi identitas,
  verifier password, database, dan memori.
- Jangan jalankan setup berulang untuk mengganti password. Jika setup sudah
  berhasil, jalankan aplikasi tanpa --setup.
- Versi ini menggunakan lokasi tetap C:\AGENT_ADRIAN\STORAGE. Jika folder
  program dipindah, penyimpanan tetap berada di lokasi tersebut.
