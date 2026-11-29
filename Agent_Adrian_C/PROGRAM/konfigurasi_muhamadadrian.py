"""Konfigurasi Agent Adrian. Program dan data disimpan lokal di Drive C:."""
import os
from pathlib import Path

VERSI = "0.2.0-c-local"
AKHIRAN = "_muhamadadrian"
# Bisa diubah melalui variabel lingkungan, tetapi default seluruh data ada di C:.
LOKASI_STORAGE = Path(os.environ.get("AGENT_ADRIAN_STORAGE", r"C:\Agent_Adrian_C\STORAGE"))


def nama(dasar: str, ekstensi: str) -> str:
    return f"{dasar}{AKHIRAN}{ekstensi}"

DAFTAR_FOLDER = [
    "SECURITY/security_logs", "DATABASE",
    "AI_MEMORY/short_term", "AI_MEMORY/long_term", "AI_MEMORY/episodic",
    "AI_MEMORY/knowledge", "AI_MEMORY/summaries",
    "DOCUMENTS/PDF", "DOCUMENTS/DOCX", "DOCUMENTS/TXT",
    "DOCUMENTS/IMAGES", "DOCUMENTS/PROCESSED",
    "MODELS/ollama", "MODELS/embeddings", "TOOLS/plugins",
    "KNOWLEDGE_INBOX", "WEB_CACHE", "OFFLINE_PACKAGES",
    "BACKUP/encrypted_backup", "LOGS/app_logs", "CONFIG",
]
DEFAULT_PREFERENSI = {"nama_pemilik": "Adrian", "bahasa": "id", "mode_offline_default": True}
DEFAULT_MODEL = {"mode": "lokal", "ollama_url": "http://127.0.0.1:11434", "model": "llama3.2:1b", "timeout_detik": 300}
DEFAULT_APP = {"batas_gagal_login": 5, "interval_pengawas_detik": 1.0, "riwayat_pesan_dikirim": 10}

class Jalur:
    def __init__(self, akar=None):
        self.akar = Path(akar) if akar else LOKASI_STORAGE
        a = self.akar
        self.security = a / "SECURITY"
        self.security_logs = self.security / "security_logs"
        self.database = a / "DATABASE"
        self.plugins = a / "TOOLS" / "plugins"
        self.config = a / "CONFIG"
        self.identitas = self.security / nama("storage_identity", ".json")
        self.verifier = self.security / nama("master_key_verifier", ".json")
        self.log_keamanan = self.security_logs / nama("security_logs", ".log")
        self.pref = self.config / nama("preferences", ".json")
        self.model_cfg = self.config / nama("model_config", ".json")
        self.app_cfg = self.config / nama("app_settings", ".json")

    def db(self, dasar: str) -> Path:
        return self.database / nama(dasar, ".db")
