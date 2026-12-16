import evdev
import sqlite3
import requests
import time
from datetime import datetime
import subprocess

TELEGRAM_TOKEN = "TOKEN_BURAYA"
CHAT_ID = "8682292456"

def telegram_bildirim(mesaj):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj}, timeout=5)
    except:
        pass

conn = sqlite3.connect('/home/pi/puantaj/puantaj.db')
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS kayitlar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kart_id TEXT,
    personel_adi TEXT,
    tarih TEXT,
    saat TEXT,
    tip TEXT
)''')
c.execute('''CREATE TABLE IF NOT EXISTS personeller (
    kart_id TEXT PRIMARY KEY,
    ad TEXT
)''')
conn.commit()

def okuyucu_bul():
    cihazlar = [evdev.InputDevice(path) for path in evdev.list_devices()]
    for cihaz in cihazlar:
        ad = cihaz.name.lower()
        if 'sycreader' in ad or 'rfid' in ad or 'syc id' in ad:
            return cihaz
    return None

KARAKTERLER = {
    2:'1', 3:'2', 4:'3', 5:'4', 6:'5',
    7:'6', 8:'7', 9:'8', 10:'9', 11:'0'
}

def kart_oku(cihaz):
    kart_id = ''
    for event in cihaz.read_loop():
        if event.type == evdev.ecodes.EV_KEY:
            veri = evdev.categorize(event)
            if veri.keystate == 1:
                if veri.scancode == 28:
                    return kart_id
                if veri.scancode in KARAKTERLER:
                    kart_id += KARAKTERLER[veri.scancode]

def kaydet(kart_id):
    simdi = datetime.now()
    tarih = simdi.strftime('%Y-%m-%d')
    saat = simdi.strftime('%H:%M:%S')

    c.execute('SELECT ad FROM personeller WHERE kart_id=?', (kart_id,))
    sonuc = c.fetchone()

    if sonuc is None:
        ad = f'Bilinmeyen ({kart_id})'
        c.execute('INSERT OR IGNORE INTO personeller VALUES (?,?)', (kart_id, ad))
        conn.commit()
    else:
        ad = sonuc[0]

    NOBETCI_KARTLAR = ['0008848121', '0005625035']

    if kart_id in NOBETCI_KARTLAR:
        saat_int = simdi.hour
        if saat_int >= 14:
            tip = 'GIRIS'
        else:
            tip = 'CIKIS'
        c.execute('INSERT INTO kayitlar (kart_id, personel_adi, tarih, saat, tip) VALUES (?,?,?,?,?)',
                  (kart_id, ad, tarih, saat, tip))
        conn.commit()
        print(f'{tip}: {ad} - {tarih} {saat}', flush=True)
        emoji = "✅" if tip == "GIRIS" else "🚪"
        telegram_bildirim(f"{emoji} {ad}\n📋 {tip}\n🕐 {saat}\n📅 {tarih}")
        try:
            with open('/tmp/puantaj_ekran', 'w') as f:
                f.write(f'{ad}|{tip}\n')
        except:
            pass
        return

    c.execute('''SELECT tip FROM kayitlar
                 WHERE kart_id=? AND tarih=?
                 ORDER BY id DESC LIMIT 1''', (kart_id, tarih))
    son = c.fetchone()

    c.execute('''SELECT tarih, saat FROM kayitlar
                 WHERE kart_id=?
                 ORDER BY id DESC LIMIT 1''', (kart_id,))
    son_kayit = c.fetchone()
    if son_kayit:
        son_zaman = datetime.strptime(f'{son_kayit[0]} {son_kayit[1]}', '%Y-%m-%d %H:%M:%S')
        fark = (datetime.now() - son_zaman).total_seconds()
        if fark < 30:
            print(f'Çok hızlı okutuldu, bekleniyor... ({int(30-fark)} sn)', flush=True)
            try:
                with open('/tmp/puantaj_ekran', 'w') as f:
                    f.write(f'{ad}|UYARI\n')
            except:
                pass
            return

    if son is None or son[0] == 'CIKIS':
        tip = 'GIRIS'
    else:
        tip = 'CIKIS'

    c.execute('INSERT INTO kayitlar (kart_id, personel_adi, tarih, saat, tip) VALUES (?,?,?,?,?)',
              (kart_id, ad, tarih, saat, tip))
    conn.commit()
    print(f'{tip}: {ad} - {tarih} {saat}', flush=True)
    emoji = "✅" if tip == "GIRIS" else "🚪"
    telegram_bildirim(f"{emoji} {ad}\n📋 {tip}\n🕐 {saat}\n📅 {tarih}")
    try:
        with open('/tmp/puantaj_ekran', 'w') as f:
            f.write(f'{ad}|{tip}\n')
    except:
        pass

def okuyucu_bul_guvenli():
    try:
        return okuyucu_bul()
    except Exception:
        return None

def okuyucu_bekle(sure=None):
    bitis = time.time() + sure if sure else None
    while True:
        cihaz = okuyucu_bul_guvenli()
        if cihaz is not None:
            return cihaz
        if bitis and time.time() >= bitis:
            return None
        time.sleep(2)

print('Puantaj sistemi başladı...', flush=True)
cihaz = okuyucu_bekle()
print(f'Okuyucu: {cihaz.name}', flush=True)
hata_sayac = 0
while True:
    try:
        kart_id = kart_oku(cihaz)
        hata_sayac = 0
        if kart_id:
            kaydet(kart_id)
    except OSError as e:
        print(f'Okuyucu bağlantısı koptu: {e}', flush=True)
        cihaz = okuyucu_bekle(30)
        if cihaz is None:
            telegram_bildirim('⚠️ RFID okuyucu 30 saniyedir bağlı değil')
            cihaz = okuyucu_bekle()
            telegram_bildirim('✅ RFID okuyucu yeniden bağlandı')
        print(f'Okuyucu hazır: {cihaz.name}', flush=True)
    except Exception as e:
        hata_sayac += 1
        if hata_sayac <= 5:
            print(f'Hata: {e}', flush=True)
        time.sleep(1)
