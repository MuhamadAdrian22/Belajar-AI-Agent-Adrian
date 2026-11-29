"""Penghubung ke AI Engine lokal (Ollama). Hanya memakai pustaka bawaan Python."""
import json
import urllib.error
import urllib.parse
import urllib.request


class ErrorAI(Exception):
    pass


def muat_config(jalur) -> dict:
    return json.loads(jalur.model_cfg.read_text(encoding="utf-8"))


def bangun_pesan(riwayat, konteks, offline: bool):
    sistem = (
        "Kamu adalah Agent Adrian, asisten AI pribadi milik Adrian. "
        "Jawab dalam bahasa Indonesia yang jelas dan jujur.\n\n"
        "ATURAN:\n"
        "1. Utamakan sumber pengetahuan lokal yang diberikan.\n"
        "2. Jangan mengarang fakta atau isi dokumen.\n"
        "3. Jangan menambahkan informasi yang tidak didukung sumber.\n"
        "4. Jika informasi tidak tersedia, katakan terus terang.\n"
        "5. Sebutkan nama file sumber jika tersedia.\n"
        "6. Jika ditanya isi dokumen, gunakan isi aslinya.\n"
        "7. Riwayat percakapan bukan bukti kebenaran.\n"
    )

    if offline:
        sistem += (
            "\nMODE OFFLINE: Gunakan model lokal dan pengetahuan lokal. "
            "Jangan mengaku melakukan pencarian internet."
        )

    if konteks:
        sistem += (
            "\n\nSUMBER PENGETAHUAN LOKAL:\n"
            + "\n".join(konteks)
            + "\nGunakan sumber tersebut sebagai dasar jawaban."
        )
    else:
        sistem += (
            "\n\nTidak ada konteks pengetahuan lokal yang ditemukan."
        )

    return [{"role": "system", "content": sistem}] + riwayat

def tanya(cfg: dict, pesan: list) -> str:
    if cfg.get("mode", "lokal") != "lokal":
        raise ErrorAI("Mode cloud belum diimplementasikan. Gunakan mode 'lokal' di model_config.")
    base = cfg["ollama_url"].rstrip("/")
    host = urllib.parse.urlparse(base).hostname
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ErrorAI("Demi privasi, mode lokal hanya boleh terhubung ke Ollama di komputer ini (localhost).")
    body = json.dumps({"model": cfg["model"], "messages": pesan, "stream": False}).encode("utf-8")
    req = urllib.request.Request(base + "/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=cfg.get("timeout_detik", 300)) as r:
            return json.loads(r.read().decode("utf-8"))["message"]["content"]
    except urllib.error.URLError:
        raise ErrorAI("Ollama tidak merespons. Pastikan Ollama berjalan dan model sudah diunduh "
                      f"(ollama pull {cfg['model']}).")
    except (KeyError, ValueError):
        raise ErrorAI("Balasan Ollama tidak dikenali.")
