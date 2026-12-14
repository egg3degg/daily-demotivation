"""Capture real screens of the live toy (mobile viewport, 2x) for the promo reels."""
import os, sys
from playwright.sync_api import sync_playwright
url = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames'); os.makedirs(OUT, exist_ok=True)
A = dict(job='office', phone='hand', gym='member', res='fit')
def shot(pg, name): pg.wait_for_timeout(450); pg.screenshot(path=os.path.join(OUT, name + '.png'))
def check(pg, k, v): pg.check(f'input[name={k}][value={v}]', force=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.goto(url); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(600)
    shot(pg, 'intro_0')
    pg.fill('#name', 'Riya'); shot(pg, 'intro_1')
    check(pg, 'job', 'office'); shot(pg, 'intro_2')
    pg.locator('fieldset').nth(1).scroll_into_view_if_needed(); check(pg, 'phone', 'hand'); shot(pg, 'intro_3')
    pg.locator('fieldset').nth(2).scroll_into_view_if_needed(); check(pg, 'gym', 'member'); shot(pg, 'intro_4')
    pg.locator('fieldset').nth(3).scroll_into_view_if_needed(); check(pg, 'res', 'fit')
    pg.locator('button[type=submit]').scroll_into_view_if_needed(); shot(pg, 'intro_5')
    pg.click('form#quiz button[type=submit]')
    for i in range(6):
        pg.evaluate(f'window.DDD.show({i})'); shot(pg, f'card_{i}')
    pg.evaluate('window.DDD.loadFonts()'); pg.wait_for_timeout(500)
    import base64
    d = pg.evaluate('window.DDD.drawShare().toDataURL("image/png")')
    open(os.path.join(OUT, 'share.png'), 'wb').write(base64.b64decode(d.split(',')[1]))
    # demotivate typing
    goal = 'go to the gym'
    for n in range(1, len(goal) + 1):
        pg.fill('#goal', goal[:n]); pg.locator('#goal').evaluate('e=>e.scrollIntoView({block:"center"})')
        pg.screenshot(path=os.path.join(OUT, f'type_{n:02d}.png'))
    pg.evaluate('''()=>{const i=document.getElementById('goal'); i.value='go to the gym';
        const L=window.DDD_LINES.putdowns.find(t=>t.includes('couch')); }''')
    pg.click('#dmForm button'); pg.wait_for_timeout(200)
    # force a known punchline for the promo
    pg.evaluate('''()=>{document.getElementById('dmOut').textContent="Go to the gym? The couch would like a word.";}''')
    pg.locator('#dmOut').evaluate('e=>e.scrollIntoView({block:"center"})'); pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, 'dm_out.png'))
    # second person for reel 2
    pg2 = ctx.new_page(); pg2.goto(url); pg2.wait_for_timeout(500)
    pg2.evaluate('window.DDD.start({job:"home",phone:"limit",gym:"walk",res:"save"},"Arjun")')
    for i in range(6):
        pg2.evaluate(f'window.DDD.show({i})'); shot(pg2, f'b_card_{i}')
    pg2.evaluate('window.DDD.loadFonts()'); pg2.wait_for_timeout(500)
    d = pg2.evaluate('window.DDD.drawShare().toDataURL("image/png")')
    open(os.path.join(OUT, 'b_share.png'), 'wb').write(base64.b64decode(d.split(',')[1]))
    b.close()
print('captured', len(os.listdir(OUT)))
