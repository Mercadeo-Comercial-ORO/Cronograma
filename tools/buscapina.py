#!/usr/bin/env python3
"""Genera buscapina/data.json (cifrado) para la landing "Informe Buscapina" (cliente).

Uso:
  python3 tools/buscapina.py --informe ruta/informe.json --clave "CONTRASEÑA" --out buscapina/data.json

  --informe  documento ruta/informe del tablero "Control Merch Buscapina" exportado con ArtifactData (action get, out_dir).
             Ya viene sin datos personales de tenderos (sin nombre del tendero ni celular) y sin la recomendación interna.
  --clave    contraseña del cliente. NO se guarda en el repositorio.
  --out      archivo de salida (AES-GCM + PBKDF2, igual que la landing de Kimby).
"""
import argparse, base64, json, re, unicodedata, os
from datetime import datetime, timedelta, timezone
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 100_000


def norm(pw):
    s = unicodedata.normalize("NFD", pw).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", "", s).lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--informe", required=True)
    ap.add_argument("--clave", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = json.load(open(a.informe, encoding="utf-8"))
    if isinstance(d, dict) and isinstance(d.get("data"), dict) and set(d) <= {"id", "data", "version", "updatedAt"}:
        d = d["data"]
    if not d.get("html"):
        raise SystemExit("ruta/informe no trae html")
    at = datetime.fromtimestamp(d.get("updatedAt", 0) / 1000, timezone(timedelta(hours=-5))).strftime("%Y-%m-%d %H:%M")
    payload = {"html": d["html"], "css": d.get("css", ""), "at": at, "imp": d.get("imp"), "vis": d.get("vis"), "pub": d.get("pub")}
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(norm(a.clave).encode())
    ct = AESGCM(key).encrypt(iv, json.dumps(payload, ensure_ascii=False).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    json.dump({"version": 1, "actualizado": at, "iter": ITER, "s": b(salt), "i": b(iv), "c": b(ct)}, open(a.out, "w"))
    print(f"buscapina/data.json generado ({at}): {payload['vis']} tiendas, {payload['pub']} público, {payload['imp']} impactos aprox.")


if __name__ == "__main__":
    main()
