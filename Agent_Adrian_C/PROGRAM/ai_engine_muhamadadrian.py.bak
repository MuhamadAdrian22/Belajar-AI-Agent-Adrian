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
        "Kamu adalah Agent Adrian, asisten AI pribadi milik Adrian. Jawab dalam bahasa Indonesia, "
        "jelas dan jujur. Jika tidak tahu atau tidak ada di ingatan, katakan terus terang, jangan menebak."
    )
    if offline:
        sistem += " Mode offline aktif: jawab hanya dari pengetahuan bawaan model dan ingatan lokal; sebutkan asalnya."
    if konteks:
        sistem += "\n\nIngatan/pengetahuan lokal yang relevan:\n" + "\n".join(konteks)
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
