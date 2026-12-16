import sqlite3
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta

DB_YOLU = '/home/pi/puantaj/puantaj.db'
CIKTI_KLASOR = '/home/pi/puantaj'

conn = sqlite3.connect(DB_YOLU)
c = conn.cursor()

TR_ALFABE = 'abcçdefgğhıijklmnoöpqrsştuüvwxyz'
GUNLER = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz']

def tr_sira(isim):
    isim = isim.replace('İ', 'i').replace('I', 'ı').lower()
    anahtar = []
    for ch in isim:
        if ch == ' ':
            anahtar.append(-1)
        elif ch in TR_ALFABE:
            anahtar.append(TR_ALFABE.index(ch))
        else:
            anahtar.append(100 + ord(ch))
    return anahtar

def fark_saat(giris, cikis):
    g = datetime.strptime(giris, '%H:%M:%S')
    ch = datetime.strptime(cikis, '%H:%M:%S')
    return (ch - g).total_seconds() / 3600

# Renkler
LACIVERT = '1F4E79'
F_BASLIK = PatternFill('solid', start_color=LACIVERT, end_color=LACIVERT)
F_HAFTASONU = PatternFill('solid', start_color='D9D9D9', end_color='D9D9D9')
F_HAFTASONU_BASLIK = PatternFill('solid', start_color='7F7F7F', end_color='7F7F7F')
F_TAM = PatternFill('solid', start_color='E2EFDA', end_color='E2EFDA')
F_EKSIK = PatternFill('solid', start_color='FFD966', end_color='FFD966')
F_NOBET = PatternFill('solid', start_color='DDEBF7', end_color='DDEBF7')
F_SERIT = PatternFill('solid', start_color='F2F2F2', end_color='F2F2F2')
BEYAZ_KALIN = Font(color='FFFFFF', bold=True)
ORTA = Alignment(horizontal='center', vertical='center')
INCE = Side(style='thin', color='BFBFBF')
KENAR = Border(left=INCE, right=INCE, top=INCE, bottom=INCE)

def kayitlari_yukle(baslangic, bitis):
    """{personel: {tarih_str: (ilk_giris, son_cikis)}}"""
    c.execute('''SELECT personel_adi, tarih, saat, tip FROM kayitlar
                 WHERE tarih >= ? AND tarih <= ?
                 ORDER BY tarih, saat''',
              (baslangic.strftime('%Y-%m-%d'), bitis.strftime('%Y-%m-%d')))
    veri = {}
    for ad, tarih, saat, tip in c.fetchall():
        gun = veri.setdefault(ad, {}).setdefault(tarih, [None, None])
        if tip == 'GIRIS' and gun[0] is None:
            gun[0] = saat
        elif tip == 'CIKIS':
            gun[1] = saat
    return veri

def hucre_metni(giris, cikis):
    """(metin, dolgu, saat_float, calisti_mi)"""
    if not giris and not cikis:
        return '', None, 0.0, False
    if giris and cikis:
        f = fark_saat(giris, cikis)
        if f >= 0:
            return f'{giris[:5]}-{cikis[:5]}', F_TAM, f, True
        # Çıkış girişten önce: gece nöbeti
        return f'Ç{cikis[:5]} G{giris[:5]}', F_NOBET, 0.0, True
    if giris:
        return f'{giris[:5]} → ?', F_EKSIK, 0.0, True
    return f'? → {cikis[:5]}', F_EKSIK, 0.0, True

def rapor_olustur(baslangic, bitis, dosya_adi, baslik):
    veri = kayitlari_yukle(baslangic, bitis)
    if not veri:
        print('Bu aralıkta kayıt bulunamadı!')
        return

    c.execute('SELECT ad FROM personeller')
    tum_isimler = set(r[0] for r in c.fetchall()) | set(veri.keys())
    personeller = sorted(tum_isimler, key=tr_sira)
    tarihler = []
    gun = baslangic
    while gun <= bitis:
        tarihler.append(gun)
        gun += timedelta(days=1)

    # ---- Hesaplamalar ----
    ozet = []
    hucreler = {}  # (personel, tarih) -> (metin, dolgu)
    for p in personeller:
        toplam, gun_sayisi, eksik = 0.0, 0, 0
        for t in tarihler:
            ts = t.strftime('%Y-%m-%d')
            g, ch = veri.get(p, {}).get(ts, (None, None))
            metin, dolgu, saat, calisti = hucre_metni(g, ch)
            hucreler[(p, ts)] = (metin, dolgu)
            if calisti:
                gun_sayisi += 1
                toplam += saat
                if dolgu is F_EKSIK:
                    eksik += 1
        ort = toplam / gun_sayisi if gun_sayisi else 0
        ozet.append((p, gun_sayisi, round(toplam, 1), round(ort, 1), eksik))

    wb = openpyxl.Workbook()

    # ================= SAYFA 1: ÖZET =================
    ws = wb.active
    ws.title = 'Özet'
    ws.merge_cells('A1:E1')
    ws['A1'] = baslik
    ws['A1'].font = Font(bold=True, size=14, color=LACIVERT)
    ws['A1'].alignment = Alignment(horizontal='left', vertical='center')
    ws.row_dimensions[1].height = 26

    basliklar = ['Personel', 'Çalışılan Gün', 'Toplam Saat', 'Günlük Ort. (saat)', 'Eksik Kayıt (gün)']
    for i, b in enumerate(basliklar, start=1):
        h = ws.cell(3, i, b)
        h.font = BEYAZ_KALIN
        h.fill = F_BASLIK
        h.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        h.border = KENAR
    ws.row_dimensions[3].height = 32

    for r, (p, gs, ts_, ort, ek) in enumerate(ozet, start=4):
        satir = [p, gs, ts_, ort, ek]
        for i, deger in enumerate(satir, start=1):
            h = ws.cell(r, i, deger)
            h.border = KENAR
            if i == 1:
                h.font = Font(bold=True)
            else:
                h.alignment = ORTA
            if r % 2 == 1:
                h.fill = F_SERIT
        ws.cell(r, 3).number_format = '0.0'
        ws.cell(r, 4).number_format = '0.0'
        if ek > 0:
            ws.cell(r, 5).fill = F_EKSIK

    for sutun, genislik in zip('ABCDE', [30, 14, 14, 18, 18]):
        ws.column_dimensions[sutun].width = genislik
    ws.freeze_panes = 'B4'
    ws.auto_filter.ref = f'A3:E{3 + len(ozet)}'
    ws.page_setup.orientation = 'portrait'
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # ================= SAYFA 2: GÜNLÜK =================
    wd = wb.create_sheet('Günlük')
    wd.cell(1, 1, 'Personel')
    wd.cell(2, 1, '')
    wd.merge_cells('A1:A2')
    wd.cell(1, 2, 'Gün')
    wd.merge_cells('B1:B2')
    wd.cell(1, 3, 'Saat')
    wd.merge_cells('C1:C2')
    for i in (1, 2, 3):
        h = wd.cell(1, i)
        h.font = BEYAZ_KALIN
        h.fill = F_BASLIK
        h.alignment = ORTA
        wd.cell(2, i).fill = F_BASLIK

    ILK = 4
    for k, t in enumerate(tarihler):
        col = ILK + k
        haftasonu = t.weekday() >= 5
        fill = F_HAFTASONU_BASLIK if haftasonu else F_BASLIK
        a = wd.cell(1, col, t.day)
        b = wd.cell(2, col, GUNLER[t.weekday()])
        for h in (a, b):
            h.font = BEYAZ_KALIN
            h.fill = fill
            h.alignment = ORTA
        wd.column_dimensions[get_column_letter(col)].width = 12.5

    wd.column_dimensions['A'].width = 30
    wd.column_dimensions['B'].width = 6
    wd.column_dimensions['C'].width = 8

    for r, (p, gs, ts_, ort, ek) in enumerate(ozet, start=3):
        a = wd.cell(r, 1, p)
        a.font = Font(bold=True)
        a.border = KENAR
        g = wd.cell(r, 2, gs)
        g.alignment = ORTA
        g.border = KENAR
        s = wd.cell(r, 3, ts_)
        s.alignment = ORTA
        s.number_format = '0.0'
        s.border = KENAR
        s.font = Font(bold=True)
        for k, t in enumerate(tarihler):
            ts = t.strftime('%Y-%m-%d')
            metin, dolgu = hucreler[(p, ts)]
            h = wd.cell(r, ILK + k, metin if metin else None)
            h.alignment = ORTA
            h.border = KENAR
            h.font = Font(size=9)
            if dolgu is not None:
                h.fill = dolgu
            elif t.weekday() >= 5:
                h.fill = F_HAFTASONU

    wd.freeze_panes = wd.cell(3, ILK)
    wd.auto_filter.ref = f'A2:{get_column_letter(ILK + len(tarihler) - 1)}{2 + len(ozet)}'
    wd.row_dimensions[1].height = 20
    wd.page_setup.orientation = 'landscape'
    wd.page_setup.paperSize = wd.PAPERSIZE_A3
    wd.page_setup.fitToWidth = 1
    wd.page_setup.fitToHeight = 0
    wd.sheet_properties.pageSetUpPr.fitToPage = True
    wd.print_title_cols = 'A:C'
    wd.print_title_rows = '1:2'

    # ================= SAYFA 3: AÇIKLAMA =================
    wa = wb.create_sheet('Açıklama')
    satirlar = [
        ('Renkler', None),
        ('Yeşil', F_TAM, 'Giriş ve çıkış var (süre hesaplandı)'),
        ('Sarı', F_EKSIK, 'Eksik kayıt: sadece giriş ya da sadece çıkış var (süre hesaplanmadı)'),
        ('Mavi', F_NOBET, 'Nöbet: Ç=çıkış, G=giriş (süre hesaplanmadı)'),
        ('Gri', F_HAFTASONU, 'Hafta sonu'),
    ]
    wa['A1'] = 'Renkler'
    wa['A1'].font = Font(bold=True, size=12)
    for i, (ad, dolgu, aciklama) in enumerate(satirlar[1:], start=2):
        wa.cell(i, 1, ad).fill = dolgu
        wa.cell(i, 2, aciklama)
    wa['A8'] = 'Notlar'
    wa['A8'].font = Font(bold=True, size=12)
    wa['A9'] = 'Süre = günün ilk girişi ile son çıkışı arasındaki fark.'
    wa['A10'] = 'Özet sayfasındaki sütun başlıklarına tıklayarak sıralama/filtreleme yapabilirsiniz.'
    wa.column_dimensions['A'].width = 14
    wa.column_dimensions['B'].width = 70

    dosya = f'{CIKTI_KLASOR}/{dosya_adi}.xlsx'
    wb.save(dosya)
    print(f'Rapor oluşturuldu: {dosya}')

# Ana menü
print('\n=== PUANTAJ RAPOR SİSTEMİ ===')
print('1. Aylık rapor')
print('2. Haftalık rapor')
secim = input('Seçim (1/2): ').strip()

AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
         'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']

if secim == '1':
    print('Örnek: 2026-05')
    ay = input('Ay: ').strip()
    try:
        yil, ay_no = map(int, ay.split('-'))
        baslangic = datetime(yil, ay_no, 1)
        if ay_no == 12:
            bitis = datetime(yil + 1, 1, 1) - timedelta(days=1)
        else:
            bitis = datetime(yil, ay_no + 1, 1) - timedelta(days=1)
    except Exception:
        print('Hatalı format!')
    else:
        rapor_olustur(baslangic, bitis, f'rapor_aylik_{ay}',
                      f'AUTFEN Puantaj - {AYLAR[ay_no - 1]} {yil}')

elif secim == '2':
    print('Örnek: 2026-05-05 (haftanın herhangi bir günü)')
    gun = input('Tarih: ').strip()
    try:
        tarih = datetime.strptime(gun, '%Y-%m-%d')
        pazartesi = tarih - timedelta(days=tarih.weekday())
        pazar = pazartesi + timedelta(days=6)
    except Exception:
        print('Hatalı format!')
    else:
        rapor_olustur(pazartesi, pazar, f'rapor_haftalik_{pazartesi.strftime("%Y-%m-%d")}',
                      f'AUTFEN Puantaj - {pazartesi.strftime("%d.%m.%Y")} / {pazar.strftime("%d.%m.%Y")}')

conn.close()
