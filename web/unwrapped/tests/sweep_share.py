import base64, itertools, io, sys
from playwright.sync_api import sync_playwright
from PIL import Image
url = sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8765/'
combos=list(itertools.product(['office','home','study','freelance','care'],['hand','once','down','limit'],['member','walk','meant','go'],['fit','save','read','organised','none']))
bad=0
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    pg=b.new_page()
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.evaluate('window.DDD.loadFonts()'); pg.wait_for_timeout(800)
    for idx,(j,ph,g,rs) in enumerate(combos):
        name = ['', 'Riya', 'Bartholomew'][idx%3]
        pg.evaluate(f'window.DDD.start({{job:"{j}",phone:"{ph}",gym:"{g}",res:"{rs}"}},"{name}")')
        d=pg.evaluate('window.DDD.drawShare().toDataURL("image/png")')
        im=Image.open(io.BytesIO(base64.b64decode(d.split(',')[1]))).convert('L')
        if idx in (0,1,2,7): im.save(f'screens/share_sweep{idx}.png')
        w,h=im.size; px=im.load(); bands=[]; inb=False
        for y in range(700,h):
            v=sum(1 for xx in range(60,1020,3) if px[xx,y]>110)
            if v>1 and not inb: s=y; inb=True
            if v<=1 and inb: bands.append((s,y)); inb=False
        low=[bb for bb in bands if bb[0]>1500]
        # overlap detection: forecast label band should start after previous band ends; check gaps negative impossible. Instead check last band end <= 1500
        if bands and bands[-1][1] > 1500: low.append(bands[-1])
        if low: bad+=1; print('low content', idx, low)
    print('errors',errs,'combos',len(combos),'bad',bad)
    b.close()
