"""Optional private wheel checks. No real credentials, system measurements or recording requests."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json, os, shutil, subprocess, tempfile, threading, unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

@unittest.skipUnless(os.environ.get('TVC_WHEEL_SOURCE'), 'Private wheel source is optional')
class WheelAccountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='wheel-account-browser-'); cls.base = Path(cls.temp.name); cls.site = cls.base/'site'; cls.site.mkdir()
        shutil.copytree(ROOT/'assets', cls.site/'assets'); shutil.copy2(ROOT/'Calsis160WheelSpacerCalc.html', cls.site/'Calsis160WheelSpacerCalc.html')
        shutil.copytree(ROOT/'examples/staff', cls.base/'tools')
        cls.policy = json.loads((Path(os.environ['TVC_WHEEL_SOURCE'])/'calsis-systems-by-account.json').read_text())
        subprocess.run([os.environ.get('TVC_NODE','node'), str(ROOT/'scripts/build-staff.cjs')], input=json.dumps({
            'source':str(cls.base/'tools'),'output':str(cls.site),'keyFile':str(cls.base/'keys.json'),
            'passwords':{'admin':'fixture-admin-password','technician':'fixture-technician-password'},
            'companyAccounts':[{'id':a,'label':a,'password':'fixture-'+a+'-password'} for a in ['ss7','ptl','sts','training']],
            'wheelSource':os.environ['TVC_WHEEL_SOURCE']}),text=True,check=True,capture_output=True)
        cls.server = ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=str(cls.site)))
        cls.thread = threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.url=f'http://127.0.0.1:{cls.server.server_port}'
        cls.pw = sync_playwright().start(); cls.browser=cls.pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pw.stop();cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.temp.cleanup()
    def test_assigned_systems_private_pictures_and_frame_navigation(self):
        catalogue=json.loads((Path(os.environ['TVC_WHEEL_SOURCE'])/'calsis-systems-all.json').read_text())
        for account in ['admin','ss7','ptl','sts']:
            for mobile in [False,True]:
                with self.subTest(account=account,mobile=mobile):
                    context=self.browser.new_context(viewport={'width':390 if mobile else 1280,'height':900},is_mobile=mobile,has_touch=mobile)
                    try:
                        page=context.new_page();errors=[];requests=[]
                        page.on('pageerror',lambda e:errors.append(type(e).__name__));page.on('request',lambda r:requests.append(r.url))
                        page.goto(self.url+'/'+account+'.html');page.locator('#password').fill('fixture-'+account+'-password');page.locator('#login-button').click()
                        expect(page.locator('#tools-panel')).to_be_visible(timeout=30000)
                        expect(page.locator('a.tool-button[href*=Calsis160]')).to_have_count(0)
                        page.locator('button.tool-button').filter(has_text='CALSIS Wheel Spacer Calculator').click()
                        frame=page.frame_locator('#tool-frame');expect(frame.locator('#systemButton')).to_be_visible()
                        ids=frame.locator('#calsis-systems').evaluate('e=>JSON.parse(e.textContent).map(s=>s.id)')
                        self.assertEqual(ids,self.policy[account]);expect(frame.locator('.back-button')).to_be_hidden()
                        expected=[s for i in ids for s in catalogue if s['id']==i]
                        expect(frame.locator('#systemButtonName')).to_have_text(expected[0]['name'])
                        frame.locator('#systemButton').click();expect(frame.locator('.system-option')).to_have_count(len(ids))
                        for s in expected:
                            card=frame.locator('.system-option[data-system="'+s['id']+'"]')
                            if s.get('offset') is None:expect(card).to_be_disabled()
                        pictures=frame.locator('.system-option img').evaluate_all('async imgs=>{await Promise.all(imgs.map(i=>i.decode()));return imgs.map(i=>({src:i.src,width:i.naturalWidth}));}')
                        self.assertTrue(all(p['src'].startswith('data:') and p['width']>0 for p in pictures))
                        # Switching ready systems must work inside an opaque srcdoc frame.
                        for s in expected:
                            if s.get('offset') is None:continue
                            if frame.locator('#systemOptions').is_hidden():frame.locator('#systemButton').click()
                            frame.locator('.system-option[data-system="'+s['id']+'"]').click()
                            expect(frame.locator('#systemButtonName')).to_have_text(s['name'])
                            frame.locator('#pipeDia').fill('300')
                            expect(frame.locator('#assemblyPanel')).to_be_visible()
                            self.assertTrue(frame.locator('#assemblySvg image').evaluate_all('nodes=>nodes.every(i=>i.href.baseVal.startsWith("data:"))'))
                        self.assertFalse(any('/assets/calsis-wheel/' in u for u in requests))
                        self.assertEqual(errors,[])
                        page.locator('#your-tools-home').click();expect(page.locator('#tools-panel')).to_be_visible();expect(page.locator('#viewer')).to_be_hidden()
                    finally:context.close()
    def test_generic_accounts_keep_public_160_link(self):
        for account in ['technician','training']:
            context=self.browser.new_context()
            try:
                page=context.new_page();page.goto(self.url+'/'+account+'.html');page.locator('#password').fill('fixture-'+account+'-password');page.locator('#login-button').click()
                link=page.locator('a.tool-button[href*=Calsis160]');expect(link).to_be_visible(timeout=30000)
                expect(page.locator('button.tool-button').filter(has_text='CALSIS Wheel Spacer Calculator')).to_have_count(0)
                link.click();expect(page.locator('.system-picker')).to_be_hidden()
                self.assertEqual(page.locator('#calsis-systems').evaluate('e=>JSON.parse(e.textContent).map(s=>s.id)'),['160'])
            finally:context.close()
