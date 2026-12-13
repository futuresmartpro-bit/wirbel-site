#!/usr/bin/env python3
"""Wirbel müşteri alanı – sunum şifreleme aracı (www.wirbel.com.tr)

Bir sunum HTML dosyasını kullanıcı adı + şifre ile AES-256-GCM olarak şifreler ve
musteri/d/<kimlik>.json dosyasına yazar. Depoda yalnız şifreli veri durur; açık HTML
depoya konmaz. Şifre çözme tarayıcıda (musteri/index.html) yapılır.

Kullanım:
  python3 tools/musteri_sifrele.py SUNUM.html "Başlık" KULLANICI_ADI
  (şifre ekrandan gizli sorulur)
Aynı kullanıcı adıyla tekrar çalıştırmak o müşterinin sunumunu günceller.
"""
import base64, getpass, gzip, hashlib, json, os, sys, unicodedata
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

ITER = 600_000


def norm(u: str) -> str:
    return unicodedata.normalize('NFC', u.strip()).lower()


def kimlik(u: str) -> str:
    return hashlib.sha256(('wirbel-musteri|' + u).encode()).hexdigest()[:32]


def sifrele(html: str, baslik: str, kullanici: str, sifre: str, kok: str) -> str:
    u = norm(kullanici)
    tuz, iv = os.urandom(16), os.urandom(12)
    anahtar = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=tuz, iterations=ITER).derive((u + '\n' + sifre).encode())
    veri = gzip.compress(json.dumps({'baslik': baslik, 'html': html}, ensure_ascii=False).encode(), 9)
    d = AESGCM(anahtar).encrypt(iv, veri, None)
    b = lambda x: base64.b64encode(x).decode()
    yol = os.path.join(kok, 'musteri', 'd', kimlik(u) + '.json')
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, 'w') as f:
        json.dump({'v': 1, 'it': ITER, 's': b(tuz), 'i': b(iv), 'd': b(d)}, f)
    return yol


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    html = open(sys.argv[1], encoding='utf-8').read()
    sifre = os.environ.get('WIRBEL_SIFRE') or getpass.getpass('Şifre: ')
    kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(sifrele(html, sys.argv[2], sys.argv[3], sifre, kok))
