"""
shoot_table.py - screenshot the tables only, no page chrome.

Playwright's element.screenshot() clips to the element's bounding box, so the
result is the table and nothing else. The viewport is sized to the content so
nothing is cut off.
"""
import os, sys, io
from playwright.sync_api import sync_playwright

OUT = r'C:\Users\YourName\Documents\3rd_paper\ocr'
HTML = os.path.join(OUT, 'ocr_table.html')
SHOT = os.path.join(OUT, 'ocr_table.png')

CHROME = None
for root in (os.path.expanduser(r'~\.cache\hyperframes\chrome'),
              os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright')):
    if not os.path.isdir(root):
        continue
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f in ('chrome-headless-shell.exe', 'chrome.exe'):
                CHROME = os.path.join(dp, f)
                break
        if CHROME:
            break
    if CHROME:
        break

print('chromium:', CHROME or '(playwright default)')

with sync_playwright() as p:
    kw = {'args': ['--force-color-profile=srgb', '--font-render-hinting=none']}
    if CHROME:
        kw['executable_path'] = CHROME
    browser = p.chromium.launch(**kw)
    page = browser.new_page(viewport={'width': 1280, 'height': 1000},
                            device_scale_factor=2)
    page.goto('file:///' + HTML.replace('\\', '/'))
    page.wait_for_load_state('networkidle')
    # size the viewport to the full document so nothing is clipped
    h = page.evaluate('document.body.scrollHeight')
    page.set_viewport_size({'width': 1280, 'height': int(h) + 20})
    page.wait_for_timeout(400)
    page.locator('.wrap').first.screenshot(path=SHOT)  # table A only
    print('A shot:', SHOT)

    # both tables together: screenshot the shared parent of the two .wrap blocks
    page.locator('body').screenshot(path=SHOT)
    print('both shot:', SHOT, os.path.getsize(SHOT) // 1024, 'KB')
    browser.close()
