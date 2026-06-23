import sqlite3
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import datetime, timedelta

conn = sqlite3.connect('/home/pi/puantaj/puantaj.db')
c = conn.cursor()

def sure_hesapla(giris, cikis):
    if not giris or not cikis:
        return '-'
    try:
        g = datetime.strptime(giris, '%H:%M:%S')
        ch = datetime.strptime(cikis, '%H:%M:%S')
        fark = (ch - g).total_seconds() / 3600
        if fark < 0:
            return '-'
        return f'{fark:.1f} saat'
    except:
        return '-'

def personelleri_getir():
    c.execute('SELECT DISTINCT personel_adi FROM kayitlar ORDER BY personel_adi')
    return [r[0] for r in c.fetchall()]

def gun_kayitlari(personel, tarih):
    c.execute('''SELECT saat, tip FROM kayitlar 
                 WHERE personel_adi=? AND tarih=?
                 ORDER BY saat''', (personel, tarih))
    kayitlar = c.fetchall()
    giris = next((s for s, t in kayitlar if t == 'GIRIS'), None)
    cikis = next((s for s, t in kayitlar if t == 'CIKIS'), None)
    return giris, cikis

def rapor_olustur(baslangic, bitis, dosya_adi):
    personeller = personelleri_getir()
    if not personeller:
        print('Kayıt bulunamadı!')
        return

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Puantaj'

    # Başlık renkleri
    baslik_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
    baslik_font = Font(color='FFFFFF', bold=True)
    giris_fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')
    cikis_fill = PatternFill(start_color='FCE4D6', end_color='FCE4D6', fill_type='solid')
    sure_fill = PatternFill(start_color='DDEBF7', end_color='DDEBF7', fill_type='solid')

    # Tarih listesi
    tarihler = []
    gun = baslangic
    while gun <= bitis:
        tarihler.append(gun)
        gun += timedelta(days=1)

    # Üst başlık satırı — Tarihler
    ws.cell(1, 1, 'Personel').font = baslik_font
    ws.cell(1, 1).fill = baslik_fill
    ws.cell(1, 1).alignment = Alignment(horizontal='center')
    ws.column_dimensions['A'].width = 25

    col = 2
    for tarih in tarihler:
        gun_adi = tarih.strftime('%a %d/%m')
        ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col+2)
        hucre = ws.cell(1, col, gun_adi)
        hucre.font = baslik_font
        hucre.fill = baslik_fill
        hucre.alignment = Alignment(horizontal='center')
        col += 3

    # Toplam sütunu
    ws.merge_cells(start_row=1, start_column=col, end_row=1, end_column=col+1)
    hucre = ws.cell(1, col, 'TOPLAM')
    hucre.font = baslik_font
    hucre.fill = baslik_fill
    hucre.alignment = Alignment(horizontal='center')

    # Alt başlık satırı
    col = 2
    for _ in tarihler:
        ws.cell(2, col, 'Giriş').fill = giris_fill
        ws.cell(2, col).font = Font(bold=True)
        ws.cell(2, col+1, 'Çıkış').fill = cikis_fill
        ws.cell(2, col+1).font = Font(bold=True)
        ws.cell(2, col+2, 'Süre').fill = sure_fill
        ws.cell(2, col+2).font = Font(bold=True)
        col += 3

    ws.cell(2, col, 'Gün').font = Font(bold=True)
    ws.cell(2, col+1, 'Saat').font = Font(bold=True)

    # Personel verileri
    for satir, personel in enumerate(personeller, start=3):
        ws.cell(satir, 1, personel)
        ws.cell(satir, 1).font = Font(bold=True)

        toplam_saat = 0
        calisilan_gun = 0
        col = 2

        for tarih in tarihler:
            tarih_str = tarih.strftime('%Y-%m-%d')
            giris, cikis = gun_kayitlari(personel, tarih_str)

            ws.cell(satir, col, giris[:-3] if giris else '-').fill = giris_fill
            ws.cell(satir, col+1, cikis[:-3] if cikis else '-').fill = cikis_fill

            sure = sure_hesapla(giris, cikis)
            ws.cell(satir, col+2, sure).fill = sure_fill

            if sure != '-':
                toplam_saat += float(sure.replace(' saat', ''))
                calisilan_gun += 1

            col += 3

        ws.cell(satir, col, calisilan_gun)
        ws.cell(satir, col+1, f'{toplam_saat:.1f} saat')

    dosya = f'/home/pi/puantaj/{dosya_adi}.xlsx'
    wb.save(dosya)
    print(f'Rapor oluşturuldu: {dosya}')

# Ana menü
print('\n=== PUANTAJ RAPOR SİSTEMİ ===')
print('1. Aylık rapor')
print('2. Haftalık rapor')
secim = input('Seçim (1/2): ').strip()

if secim == '1':
    print('Örnek: 2026-05')
    ay = input('Ay: ').strip()
    try:
        yil, ay_no = map(int, ay.split('-'))
        baslangic = datetime(yil, ay_no, 1)
        if ay_no == 12:
            bitis = datetime(yil+1, 1, 1) - timedelta(days=1)
        else:
            bitis = datetime(yil, ay_no+1, 1) - timedelta(days=1)
        rapor_olustur(baslangic, bitis, f'rapor_aylik_{ay}')
    except:
        print('Hatalı format!')

elif secim == '2':
    print('Örnek: 2026-05-05 (haftanın herhangi bir günü)')
    gun = input('Tarih: ').strip()
    try:
        tarih = datetime.strptime(gun, '%Y-%m-%d')
        pazartesi = tarih - timedelta(days=tarih.weekday())
        pazar = pazartesi + timedelta(days=6)
        hafta_adi = pazartesi.strftime('%Y-%m-%d')
        rapor_olustur(pazartesi, pazar, f'rapor_haftalik_{hafta_adi}')
    except:
        print('Hatalı format!')

conn.close()
