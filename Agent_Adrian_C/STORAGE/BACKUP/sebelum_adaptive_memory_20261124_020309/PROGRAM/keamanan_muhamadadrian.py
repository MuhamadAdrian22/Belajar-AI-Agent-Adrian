"""Master Password, identitas harddisk, dan pengawas pelepasan harddisk."""
import hashlib
import hmac
import json
import secrets
import threading
import uuid
from datetime import datetime

N, R, P = 2 ** 15, 8, 1
MAXMEM = 128 * 1024 * 1024


class ErrorTerkunci(Exception):
    """Dilempar saat data diakses ketika aplikasi sedang terkunci."""


def _scrypt(password: str, salt: bytes, n=N, r=R, p=P) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p,
                          maxmem=MAXMEM, dklen=32)


def catat_keamanan(jalur, pesan: str):
    try:
        with open(jalur.log_keamanan, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')} | {pesan}\n")
    except OSError:
        pass  # harddisk mungkin sudah dilepas


def siapkan_keamanan(jalur, password: str):
    """Setup pertama: buat identitas harddisk dan verifier Master Password (password asli tidak disimpan)."""
    if jalur.verifier.exists():
        raise FileExistsError("Keamanan sudah disiapkan sebelumnya.")
    salt_v, salt_k = secrets.token_bytes(16), secrets.token_bytes(16)
    verifier = {
        "versi": 1, "kdf": "scrypt", "n": N, "r": R, "p": P,
        "salt_verifikasi": salt_v.hex(),
        "salt_kunci_db": salt_k.hex(),
        "hash_verifikasi": _scrypt(password, salt_v).hex(),
    }
    identitas = {"id": uuid.uuid4().hex, "dibuat": datetime.now().isoformat(timespec="seconds")}
    jalur.verifier.write_text(json.dumps(verifier, indent=2), encoding="utf-8")
    jalur.identitas.write_text(json.dumps(identitas, indent=2), encoding="utf-8")
    catat_keamanan(jalur, "setup keamanan selesai")


class SesiAman:
    """Menyimpan kunci di memori hanya selama sesi terbuka; mengunci otomatis jika harddisk dilepas."""

    def __init__(self, jalur, interval: float = 1.0):
        self.jalur = jalur
        self.interval = interval
        self._kunci = None
        self._id = None
        self._terkunci = True
        self._lock = threading.Lock()
        self._callbacks = []
        self._stop = threading.Event()
        self._thread = None

    @property
    def terkunci(self) -> bool:
        return self._terkunci

    def saat_kunci(self, fungsi):
        self._callbacks.append(fungsi)

    def _baca_id(self):
        try:
            return json.loads(self.jalur.identitas.read_text(encoding="utf-8"))["id"]
        except (OSError, ValueError, KeyError):
            return None

    def drive_terpasang(self) -> bool:
        return self._baca_id() is not None

    def buka(self, password: str) -> bool:
        id_sekarang = self._baca_id()
        if id_sekarang is None:
            return False
        if self._id is not None and id_sekarang != self._id:
            catat_keamanan(self.jalur, "ditolak: harddisk berbeda dari sesi sebelumnya")
            return False
        try:
            v = json.loads(self.jalur.verifier.read_text(encoding="utf-8"))
            n, r, p = v["n"], v["r"], v["p"]
            hash_cek = _scrypt(password, bytes.fromhex(v["salt_verifikasi"]), n, r, p)
            if not hmac.compare_digest(hash_cek, bytes.fromhex(v["hash_verifikasi"])):
                catat_keamanan(self.jalur, "login gagal: password salah")
                return False
            kunci = _scrypt(password, bytes.fromhex(v["salt_kunci_db"]), n, r, p)
        except (OSError, ValueError, KeyError):
            return False
        with self._lock:
            self._kunci = bytearray(kunci)
            self._id = id_sekarang
            self._terkunci = False
        catat_keamanan(self.jalur, "login berhasil")
        return True

    def kunci(self, alasan: str):
        with self._lock:
            if self._terkunci:
                return
            self._terkunci = True
            if self._kunci is not None:
                for i in range(len(self._kunci)):
                    self._kunci[i] = 0
            self._kunci = None
        catat_keamanan(self.jalur, f"aplikasi dikunci: {alasan}")
        for cb in self._callbacks:
            try:
                cb(alasan)
            except Exception:
                pass

    def kunci_hex(self) -> str:
        with self._lock:
            if self._terkunci or self._kunci is None:
                raise ErrorTerkunci("Aplikasi terkunci.")
            return bytes(self._kunci).hex()

    def _awasi(self):
        while not self._stop.wait(self.interval):
            if not self._terkunci and self._baca_id() != self._id:
                self.kunci("harddisk dilepas")

    def mulai_pengawas(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._awasi, daemon=True)
        self._thread.start()

    def berhenti(self):
        self._stop.set()
