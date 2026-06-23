import evdev

KARAKTERLER = {
    2:'1', 3:'2', 4:'3', 5:'4', 6:'5',
    7:'6', 8:'7', 9:'8', 10:'9', 11:'0'
}

cihazlar = [evdev.InputDevice(path) for path in evdev.list_devices()]
cihaz = cihazlar[0]
print(f'Okuyucu: {cihaz.name}')
print('Kartı okutun...')

while True:
    kart_id = ''
    for event in cihaz.read_loop():
        if event.type == evdev.ecodes.EV_KEY:
            veri = evdev.categorize(event)
            if veri.keystate == 1:
                if veri.scancode == 28:
                    print(f'Kart ID: {kart_id}')
                    kart_id = ''
                    print('Sonraki kartı okutun...')
                    break
                if veri.scancode in KARAKTERLER:
                    kart_id += KARAKTERLER[veri.scancode]
