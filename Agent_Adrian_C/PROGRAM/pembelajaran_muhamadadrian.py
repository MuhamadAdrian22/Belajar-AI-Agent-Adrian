"""Modul pembelajaran dokumen Agent Adrian."""
import hashlib
from pathlib import Path

from pypdf import PdfReader
from docx import Document


FORMAT_DIDUKUNG = {".txt", ".pdf", ".docx"}


def baca_dokumen(jalur):
    jalur = Path(jalur)
    ekstensi = jalur.suffix.lower()

    if ekstensi == ".txt":
        return jalur.read_text(encoding="utf-8-sig", errors="replace")

    if ekstensi == ".pdf":
        reader = PdfReader(str(jalur))
        if reader.is_encrypted:
            raise ValueError("PDF terenkripsi tidak dapat dibaca.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if ekstensi == ".docx":
        doc = Document(str(jalur))
        paragraf = [p.text for p in doc.paragraphs]
        for tabel in doc.tables:
            for baris in tabel.rows:
                paragraf.append(" | ".join(sel.text for sel in baris.cells))
        return "\n".join(paragraf)

    raise ValueError("Format dokumen tidak didukung.")


def pecah_teks(teks, ukuran=1000, tumpang_tindih=100):
    teks = " ".join(teks.split())
    if not teks:
        return []

    potongan = []
    awal = 0

    while awal < len(teks):
        akhir = min(awal + ukuran, len(teks))
        bagian = teks[awal:akhir].strip()

        if bagian:
            potongan.append(bagian)

        if akhir >= len(teks):
            break

        awal = akhir - tumpang_tindih

    return potongan


def pelajari_dokumen(db, jalur_file):
    jalur = Path(jalur_file).resolve()

    if not jalur.is_file():
        raise FileNotFoundError(f"Dokumen tidak ditemukan: {jalur}")

    if jalur.suffix.lower() not in FORMAT_DIDUKUNG:
        raise ValueError("Gunakan file TXT, PDF, atau DOCX.")

    teks = baca_dokumen(jalur)

    if not teks.strip():
        raise ValueError("Dokumen tidak memiliki teks yang dapat dibaca.")

    sidik = hashlib.sha256(teks.encode("utf-8")).hexdigest()
    judul = f"{jalur.name} [sha256:{sidik}]"

    sudah_ada = db._exec(
        "knowledge",
        "SELECT COUNT(*) FROM pengetahuan WHERE sumber=? AND judul=?",
        (str(jalur), judul),
        True
    )[0][0]

    if sudah_ada:
        return "Dokumen ini sudah pernah dipelajari. Tidak ada duplikasi."

    bagian = pecah_teks(teks)

    for nomor, isi in enumerate(bagian, start=1):
        db._exec(
            "knowledge",
            "INSERT INTO pengetahuan (waktu, judul, sumber, isi, status) "
            "VALUES (datetime('now','localtime'), ?, ?, ?, 'menunggu')",
            (f"{judul} - Bagian {nomor}", str(jalur), isi)
        )

    return (
        f"Dokumen berhasil dipelajari.\n"
        f"Nama: {jalur.name}\n"
        f"Jumlah potongan: {len(bagian)}\n"
        f"Status: menunggu pemeriksaan"
    )
