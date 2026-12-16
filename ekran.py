import os
import select
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

FB_DEV = '/dev/fb0'
WIDTH, HEIGHT = 480, 320

def fb_yaz(img):
    img_rgb = img.convert('RGB')
    raw = img_rgb.tobytes()
    pixels = []
    for i in range(0, len(raw), 3):
        r, g, b = raw[i], raw[i+1], raw[i+2]
        rgb565 = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        pixels.append(rgb565.to_bytes(2, 'little'))
    with open(FB_DEV, 'wb') as f:
        f.write(b''.join(pixels))

try:
    font_buyuk = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 45)
    font_orta = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
    font_kucuk = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 25)
except:
    font_buyuk = ImageFont.load_default()
    font_orta = ImageFont.load_default()
    font_kucuk = ImageFont.load_default()

son_ad = ''
son_tip = ''
mesaj_zamani = 0
uyari_zamani = 0
uyari_ad = ''
son_guncelleme = ''

fifo_path = '/tmp/puantaj_ekran'
if not os.path.exists(fifo_path):
    os.mkfifo(fifo_path)

fifo = open(fifo_path, 'r')
print('Ekran servisi basladi...')

while True:
    simdi = datetime.now()
    saat = simdi.strftime('%H:%M:%S')

    r, _, _ = select.select([fifo], [], [], 1)
    if r:
        satir = fifo.readline().strip()
        if satir and '|' in satir:
            parcalar = satir.split('|')
            ad = parcalar[0]
            tip = parcalar[1]
            if tip == 'UYARI':
                uyari_ad = ad
                uyari_zamani = simdi.timestamp()
            else:
                son_ad = ad
                son_tip = tip
                mesaj_zamani = simdi.timestamp()

    gecen = (simdi.timestamp() - mesaj_zamani)
    uyari_gecen = (simdi.timestamp() - uyari_zamani)
    guncelleme = saat + son_ad + son_tip + str(int(gecen < 5)) + str(int(uyari_gecen < 5))
    if guncelleme == son_guncelleme:
        continue
    son_guncelleme = guncelleme

    img = Image.new('RGB', (WIDTH, HEIGHT), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    tarih = simdi.strftime('%d/%m/%Y')

    draw.text((240, 20), saat, font=font_buyuk, fill=(255,255,255), anchor='mt')
    draw.text((240, 80), tarih, font=font_kucuk, fill=(200,200,200), anchor='mt')

    if uyari_ad and uyari_gecen < 5:
        draw.text((240, 150), 'COK HIZLI OKUTULDU!', font=font_orta, fill=(255,165,0), anchor='mt')
        draw.text((240, 200), uyari_ad, font=font_orta, fill=(255,255,255), anchor='mt')
    elif son_ad and gecen < 5:
        if son_tip == 'GIRIS':
            renk = (0, 220, 0)
            mesaj = 'HOSGELDINIZ'
        else:
            renk = (220, 0, 0)
            mesaj = 'IYI GUNLER'
        draw.text((240, 150), mesaj, font=font_orta, fill=renk, anchor='mt')
        draw.text((240, 200), son_ad, font=font_orta, fill=(255,255,255), anchor='mt')

    try:
        fb_yaz(img)
    except Exception as e:
        print(f'FB hatasi: {e}')
