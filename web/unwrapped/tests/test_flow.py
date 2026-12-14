import sys, json
from playwright.sync_api import sync_playwright
url = sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8765/'
errs=[]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
    reqs=[]
    pg.on('request', lambda r: reqs.append(r.url))
    pg.goto(url); pg.wait_for_load_state('networkidle')
    pg.click('button[type=submit]')
    print('error shown:', pg.is_visible('#form-error'))
    pg.fill('#name','Riya')
    for k,v in [('job','office'),('phone','hand'),('gym','member'),('res','fit')]:
        pg.check(f'input[name={k}][value={v}]', force=True)
    pg.click('button[type=submit]')
    pg.wait_for_timeout(500)
    n = pg.locator('.card').count(); print('cards', n)
    for i in range(n):
        pg.evaluate(f'window.DDD.show({i})'); pg.wait_for_timeout(450)
        pg.screenshot(path=f'screens/card{i+1}.png')
        print(i+1, pg.locator('.card.active').inner_text().replace('\n',' | ')[:300])
    pg.fill('#goal','go to the gym'); pg.click('#dmForm button'); print('dm:', pg.inner_text('#dmOut'))
    pg.fill('#goal','get a promotion'); pg.click('#dmForm button'); print('dm:', pg.inner_text('#dmOut'))
    pg.fill('#goal','<b>save money</b>'); pg.click('#dmForm button'); print('dm:', pg.inner_text('#dmOut'))
    pg.evaluate('window.DDD.loadFonts()'); pg.wait_for_timeout(500)
    d = pg.evaluate('window.DDD.drawShare().toDataURL("image/png")')
    import base64; open('screens/share.png','wb').write(base64.b64decode(d.split(',')[1]))
    print('storage:', pg.evaluate('[localStorage.length, sessionStorage.length, document.cookie]'))
    print('requests:', sorted(set(u.split('/')[2] for u in reqs)))
    # variety sweep
    outs=set()
    for job in ['office','home','study','freelance','care']:
      for ph in ['hand','once','down','limit']:
        for g in ['member','walk','meant','go']:
          for rs in ['fit','save','read','organised','none']:
            cs = pg.evaluate(f'window.DDD.buildCards({{job:"{job}",phone:"{ph}",gym:"{g}",res:"{rs}"}},"")')
            outs.add(json.dumps(cs))
    print('distinct combos', len(outs))
    b.close()
print('errors', errs)
