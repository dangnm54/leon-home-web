"""Builds web-src/ (index.html, img/) from the photo folder "bnb photo" next to it.

Edit the DATA section, then run:  python3 src/build.py   (needs Pillow)
Page styles are in style.css, behaviour in app.js. Text is written "Vietnamese|English".
"""
import json, math, os, re
from PIL import Image, ImageFilter, ImageOps

# ---------- DATA ----------
# room: (price per night, tag, photos; the first photo is the cover)
ROOMS = {
    1: (800_000,   '', '10 02 03 08 09 11 12 04 05 07 13 14 15 16 21'),
    2: (1_200_000, 'Ban công · bồn tắm ngoài trời|Balcony · outdoor bathtub', '08 03 02 04 05 06 07 09 10 11 12 13 14 15 17 18 19 20 21 22 27'),
    3: (800_000,   '', '08 02 03 12 04 05 07 09 10 11 13 14 19'),
    4: (1_200_000, 'Ban công riêng|Private balcony', '11 01 02 03 04 05 06 08 09 10 12 13 14 15 16 17 18 19 20 21 22 23 28'),
    5: (700_000,   'Gác lửng|Loft bed', '11 02 03 04 05 07 08 09 10 12 13 14 15 16 17 18 19 20 25'),
    6: (1_200_000, 'Ban công · bồn tắm ngoài trời|Balcony · outdoor bathtub', '01 03 04 02 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20 22 23 24 25 26 31'),
    7: (700_000,   'Gác lửng|Loft bed', '01 02 03 08 09 10 11 21 22 06 05 12 13 14'),
    8: (1_000_000, 'Ban công · gác lửng|Balcony · loft bed', '01 02 03 04 06 07 08 09 10 11 12 13 14 16 17 18 19 20 21 22 23 24 05 26 31 30'),
}
BUILDINGS = {
    'a': dict(name='Đề Thám|De Tham', rooms=range(1, 7),
              address='114/1 Đề Thám, Phường Cầu Ông Lãnh (Quận 1), HCMC',
              map='https://maps.app.goo.gl/VmZxtwYWs1AVd5Tj7',
              fact='Không có thang máy, nhưng nhân viên có thể xách hành lý giúp bạn (8:00–17:00, vui lòng báo trước 1 ngày)|No elevator, but our staff can carry your luggage (8am–5pm, please tell us 1 day ahead)',
              perk='Đặt trực tiếp: tặng voucher massage miễn phí|Book direct: free massage voucher',
              minutes=(5, 10, 30),
              photos=[('DT', '01'), ('DT', '02'), (1, '18'), (1, '19'), (1, '06'), (1, '20'), (5, '24')]),
    'b': dict(name='Trường Sa|Truong Sa', rooms=(7, 8),
              address='812/11 Trường Sa, Phường Nhiêu Lộc (Quận 3), HCMC',
              map='https://maps.app.goo.gl/mzVybqYzi8W5Mibo8',
              fact='Có thang máy|Elevator',
              perk=None,
              minutes=(12, 15, 18),
              photos=[('TS', '01'), (7, '04'), (8, '36'), (7, '24'), (7, '17'), (8, '27'), (7, '23'), (7, '20')]),
}
RULES = ['Check-in 14:00|Check-in 14:00', 'Check-out 11:00|Check-out 11:00',
         'Gửi hành lý miễn phí|Free luggage drop', 'Máy giặt sấy miễn phí|Free washer-dryer',
         'Giữ xe máy miễn phí|Free motorbike parking']
DISCOUNTS = ['Từ 3 đêm: giảm 5%|3+ nights: 5% off', 'Từ 7 đêm: giảm 10%|7+ nights: 10% off',
             'Từ 30 đêm: giảm 15%|30+ nights: 15% off']
AMENITIES = ['Có bếp đầy đủ dụng cụ|Access to a fully-equipped kitchen', 'Toilet riêng|Private toilet',
             'Tủ lạnh, điều hoà|Fridge, air-con', 'Lò vi sóng, ấm đun|Microwave, kettle',
             'Smart TV, Netflix (có sẵn tài khoản), Wifi|Smart TV, Netflix with account, Wifi',
             'Máy sấy tóc, bàn là|Hair dryer, iron']
PLACES = [  # one line per entry in "minutes"
    'phút đến phố Bùi Viện, chợ Bến Thành|mins to Bui Vien, Ben Thanh Market',
    'phút đến Nhà thờ Đức Bà, Dinh Độc Lập, Nhà hát Thành phố, Bảo tàng Chứng tích Chiến tranh|mins to Notre Dame Cathedral, Independence Palace, Opera House, War Remnants Museum',
    'phút đến sân bay quốc tế Tân Sơn Nhất|mins to the International Airport',
]
PHONE = '+84 38 683 2573'
SOCIAL = {'tiktok': 'https://www.tiktok.com/@leon_homee',
          'instagram': 'https://www.instagram.com/leon_homee/',
          'facebook': 'https://www.facebook.com/Leon.Homee'}
# room: (floor, m2, sqft)
SPACE = {1: (1, 15, 162), 2: (1, 38, 410), 3: (2, 15, 162), 4: (2, 38, 410),
         5: (3, 12, 130), 6: (3, 30, 323), 7: (5, 18, 194), 8: (5, 25, 269)}
CROP = {('TS', '01'): (0, 0, 1717, 1685),  # cuts the rental banner with a phone number
        (7, '04'): (0, 58, 1200, 800)}  # cuts off a rental banner that shows a phone number
FONTS = ('lora-latin-400-normal.woff2', 'lora-vietnamese-400-normal.woff2')

# ---------- IMAGES ----------
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, '..'))
PHOTOS = os.path.join('..', 'bnb photo')  # originals stay outside the repo
made = set()

def load(room, num):
    im = ImageOps.exif_transpose(Image.open(f'{PHOTOS}/{"Building" if isinstance(room, str) else "Leon"}-{room}/{num}.jpeg')).convert('RGB')
    return im.crop(CROP[(room, num)]) if (room, num) in CROP else im

def save(im, name, quality):
    im.save(f'img/{name}.webp', 'WEBP', quality=quality, method=4)
    made.add(f'{name}.webp')

def gallery(key, items):
    """Full-size photos plus one thumbnail sheet (4 per row) for a pop-up."""
    w, h, cols = 400, 267, 4
    rows = math.ceil(len(items) / cols)
    sheet = Image.new('RGB', (w * cols, h * rows), (240, 238, 230))
    for i, (room, num) in enumerate(items):
        im = load(room, num)
        sheet.paste(ImageOps.fit(im, (w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
        im.thumbnail((1200, 1200), Image.LANCZOS)
        save(im, f'{room}-{num}', 70)
    save(sheet, f'sheet-{key}', 66)
    return {'p': [f'{r}-{n}' for r, n in items], 'rows': rows}

# ---------- TAB ICON ----------
def icon(size, name):
    """Logo letters from src/logo.png, as wide as a square icon allows."""
    logo = Image.open(os.path.join(HERE, 'logo.png')).convert('RGB')
    mask = logo.convert('L').point(lambda v: min(255, max(0, (v - 185) * 5)))
    big = Image.new('L', (600, 600), 0)
    mask = mask.resize((588, round(588 * mask.height / mask.width)), Image.LANCZOS)
    big.paste(mask, (6, (600 - mask.height) // 2))
    big = big.filter(ImageFilter.MaxFilter(9 if size < 100 else 5))  # thicker lines stay visible when tiny
    out = Image.new('RGB', (600, 600), logo.getpixel((2, 2)))
    out.paste((255, 253, 245), mask=big)
    out.resize((size, size), Image.LANCZOS).save(name, optimize=True)

icon(64, 'favicon.png')
icon(180, 'apple-touch-icon.png')

# ---------- HTML ----------
def t(text):
    vi, en = text.split('|')
    return f'<i class="vi">{vi}</i><i class="en">{en}</i>'

def info(title, items):
    li = ''.join(f'<li>{t(x)}</li>' for x in items)
    return f'<div class="info"><h2>{t(title)}</h2><ul>{li}</ul></div>'

def card(n, count):
    price, tag, _ = ROOMS[n]
    money = f'{price:,}'.replace(',', '.') + 'đ'
    floor, m2, sqft = SPACE[n]
    note = f'<p>{t(f"Lầu {floor}|Floor {floor}")} · {m2} m² ({sqft} ft²)</p>' + (f'<p>{t(tag)}</p>' if tag else '')
    return (f'<a class="card" href="#r{n}" data-g="r{n}">'
            f'<div class="ph"><img src="img/cover-{n}.webp" width="720" height="480" alt="Leon {n}" loading="lazy" decoding="async">'
            f'<span>{count} {t("ảnh|photos")}</span></div>'
            f'<div class="tx"><div class="row"><h3>Leon {n}</h3><b>{money}<small> / {t("đêm|night")}</small></b></div>{note}</div></a>')

def building(key, b, galleries):
    vi, en = b['name'].split('|')
    near = info('Khoảng cách|How far', ['|'.join(f'{m} {s}' for s in place.split('|')) for m, place in zip(b['minutes'], PLACES)])
    perk = f'<p class="perk"><span aria-hidden="true">🎁</span> {t(b["perk"])}</p>' if b['perk'] else ''
    cards = ''.join(card(n, len(galleries[f'r{n}']['p'])) for n in b['rooms'])
    return f'''<section>
<div class="name"><span class="badge" aria-hidden="true">{key.upper()}</span><h2>{t(f"Toà nhà {vi}|{en} building")}</h2></div>
<ul class="facts"><li>{b["address"]}</li><li class="mut">{t(b["fact"])}</li></ul>{perk}
<div class="near">{near}</div>
<p class="acts"><a class="btn" href="#b{key}" data-g="b{key}">{t("Ảnh toà nhà|Building photos")} ({len(b["photos"])})</a>
<a class="btn" href="{b["map"]}" target="_blank" rel="noopener"><span aria-hidden="true">📍</span> {t("Bản đồ|Map")}</a></p>
<div class="grid">{cards}</div>
</section>'''

def read(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return f.read()

def svg(name):
    code = read(f'icons/{name}.svg')
    code = code[code.index('<svg'):]
    code = re.sub(r'<title>.*?</title>|\s(width|height|role|class)="[^"]*"', '', code)
    return re.sub(r'\s+', ' ', code).strip().replace('<svg', '<svg class="ic" aria-hidden="true"', 1)

def icon_link(name, url):
    return f'<a class="btn ico" href="{url}" target="_blank" rel="noopener" aria-label="{name.title()}">{svg(name)}</a>'

def footer():
    number = PHONE.replace(' ', '').lstrip('+')
    # one number, three ways to reach it
    ways = [('phone', f'tel:+{number}'), ('zalo', f'https://zalo.me/{number}'), ('whatsapp', f'https://wa.me/{number}')]
    chat = ''.join(f'<a class="btn ico" href="{url}" rel="noopener" aria-label="{name.title()}">{svg(name)}</a>' for name, url in ways)
    links = ''.join(icon_link(name, url) for name, url in SOCIAL.items())
    return f'''<footer id="book">
<h2>Text us to book</h2>
<div class="contact"><p class="num">{PHONE}</p><div class="ways">{chat}</div></div>
<p class="social">{links}</p>
</footer>'''

# ---------- BUILD ----------
os.makedirs('img', exist_ok=True)

galleries = {}
for n, (_, _, photos) in ROOMS.items():
    nums = photos.split()
    galleries[f'r{n}'] = dict(gallery(f'r{n}', [(n, x) for x in nums]), title=f'Leon {n}')
    save(ImageOps.fit(load(n, nums[0]), (720, 480), Image.LANCZOS), f'cover-{n}', 70)
for key, b in BUILDINGS.items():
    vi, en = b['name'].split('|')
    galleries[f'b{key}'] = dict(gallery(f'b{key}', b['photos']), title=t(f'Toà nhà {vi}|{en} building'))

# images no longer used are moved out of the site, never deleted
for name in set(os.listdir('img')) - made:
    os.makedirs('src/unused', exist_ok=True)
    os.replace(f'img/{name}', f'src/unused/{name}')

preload = ''.join(f'<link rel="preload" href="fonts/{f}" as="font" type="font/woff2" crossorigin>' for f in FONTS)
page = f'''<!DOCTYPE html>
<html lang="vi" data-l="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#faf9f5">
<title>LEON Home - Phòng và giá</title>
<link rel="icon" type="image/png" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
{preload}
<style>
{read("style.css")}</style>
</head>
<body>
<a class="skip" href="#rooms">{t("Đến danh sách phòng|Skip to rooms")}</a>
<header class="top"><div class="bar"><h1 translate="no" aria-label="LEON Home">L<span class="mac">E</span>ON Home</h1><div class="btns"><button id="lang" aria-label="Tiếng Việt / English"><span class="lv">VN</span> | <span class="le">EN</span></button><a class="btn book" href="#book">Book now</a></div></div></header>
<main>
<div class="two">{info("Nội quy chung|House rules", RULES)}{info("Mọi phòng đều có|Every room has", AMENITIES)}{info("Giảm giá theo số ngày ở|Long-stay discounts", DISCOUNTS)}</div>
<div id="rooms">
{"".join(building(k, b, galleries) for k, b in BUILDINGS.items())}
</div>
{footer()}
</main>
<dialog id="s" aria-labelledby="tt"><div class="sh"><h2 id="tt"></h2><button id="bk"><span aria-hidden="true">✕</span> {t("Đóng|Close")}</button></div><div id="g"></div></dialog>
<dialog id="v" aria-label="Photo"><img id="big" alt=""><button id="x" aria-label="Close">✕</button><button id="pv" aria-label="Previous">‹</button><button id="nx" aria-label="Next">›</button><span id="ct" aria-live="polite"></span></dialog>
<script>
{read("app.js").replace("__G__", json.dumps(galleries, ensure_ascii=False, separators=(",", ":")))}</script>
</body>
</html>
'''
with open('index.html', 'w', encoding='utf-8') as f:
    f.write(page)

files = ['index.html', 'favicon.png', 'apple-touch-icon.png'] + [f'img/{x}' for x in made] + [f'fonts/{x}' for x in FONTS]
mb = lambda xs: round(sum(os.path.getsize(x) for x in xs) / 1e6, 2)
print(len(files), 'files', mb(files), 'MB; first view', mb([x for x in files if 'cover-' in x or 'fonts' in x or x == 'index.html']), 'MB')
