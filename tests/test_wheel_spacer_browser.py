"""Real-browser checks for the dimensioned CALSIS wheel assembly diagram."""
import json
import re
from pathlib import Path
import unittest
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class WheelSpacerBrowserTests(unittest.TestCase):
    def test_actual_stack_geometry_images_and_mobile(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto((ROOT / 'Calsis160WheelSpacerCalc.html').as_uri())
                expect(page.locator('#assemblyPanel')).to_be_hidden()
                # Drawing example, rounding both ways, multiple thin blocks,
                # no spacers after rounding, and a 90 mm total built from the
                # existing sizes with the default original kit.
                for diameter, stack, bolt, pieces in [
                    ('242.3', 40, 65, [40]),
                    ('180', 9, 35, [5, 3, 1]),
                    ('179', 8, 35, [5, 3]),
                    ('467', 152, 180, [40, 40, 40, 20, 10, 1, 1]),
                    ('162.5', 0, 25, []),
                    ('342.3', 90, 110, [40, 40, 10]),
                ]:
                    with self.subTest(diameter=diameter):
                        page.locator('#pipeDia').fill(diameter)
                        expect(page.locator('#boltValue')).to_have_text(f'M8 × {bolt}')
                        expect(page.locator('#assemblyPanel')).to_be_visible()
                        geometry = page.locator('#assemblySvg').evaluate('''svg => {
                            const box = selector => {
                                const r = svg.querySelector(selector);
                                return Object.fromEntries(['x','y','width','height'].map(k => [k,Number(r.getAttribute(k))]));
                            };
                            return {wheel:box('#wheelImage'), bolt:box('#boltShaft'),
                                pieces:[...svg.querySelectorAll('.spacer')].map(r => ({
                                    mm:Number(r.dataset.mm), y:Number(r.getAttribute('y')),
                                    height:Number(r.getAttribute('height')),width:Number(r.getAttribute('width'))
                                }))};
                        }''')
                        self.assertEqual([p['mm'] for p in geometry['pieces']], pieces)
                        scale = geometry['wheel']['width'] / 63
                        bottom = geometry['wheel']['y'] + 31.9 * scale
                        self.assertAlmostEqual(geometry['bolt']['y'], bottom - 7.5 * scale)
                        self.assertAlmostEqual(geometry['bolt']['height'], bolt * scale)
                        self.assertAlmostEqual(geometry['bolt']['x'] + 4 * scale,
                                               geometry['wheel']['x'] + 9 * scale)
                        for piece in geometry['pieces']:
                            self.assertAlmostEqual(piece['width'], 63.5 * scale)
                            self.assertAlmostEqual(piece['y'], bottom)
                            self.assertAlmostEqual(piece['height'], piece['mm'] * scale)
                            bottom += piece['height']
                        engagement = bolt - 7.5 - stack
                        tip = geometry['bolt']['y'] + geometry['bolt']['height']
                        self.assertAlmostEqual(tip - bottom, engagement * scale)
                        expect(page.locator('#assemblySummary')).to_contain_text(f'{engagement:g} mm engagement')

                # Stock lengths step by 10 mm from 70 onward. These ranges
                # independently cover both ends of the transition and the new
                # engagement allowance (42 mm stack allows 21.5 mm engagement).
                for stack, minimum, maximum in [(40,55,65),(41,55,70),(42,55,70),
                                                (45,60,70),(50,65,70),(51,65,80),
                                                (57,70,80),(58,80,80)]:
                    page.locator('#pipeDia').fill(str(2 * stack + 162.3))
                    expect(page.locator('#boltValue')).to_have_text(f'M8 × {maximum}')
                    expect(page.locator('.bolt-range-end .bolt-name')).to_have_text(
                        [f'M8 × {minimum}', f'M8 × {maximum}'])
                    self.assertLessEqual(maximum - stack - 7.5, 22)
                expect(page.locator('#assemblySvg')).not_to_contain_text('Wheel Ø')
                self.assertEqual(page.locator('#pipeDia').evaluate(
                    "e => getComputedStyle(e).appearance"), 'textfield')
                # The supplied PNGs must really decode, not just have an href.
                for asset in ['wheel-bracket.png', 'thread-20mm.png', '90mm-t-spacer.png']:
                    loaded = page.evaluate('''async url => {
                        const im = new Image(); im.src = url; await im.decode();
                        return im.naturalWidth > 0 && im.naturalHeight > 0;
                    }''', f'assets/calsis-wheel/{asset}')
                    self.assertTrue(loaded)
                page.locator('#pipeDia').fill('242.3')
                expect(page.locator('#assemblySvg .spacer')).to_have_count(1)
                expect(page.locator('#showBoltPath, #assemblyExample, #boltBreakdown')).to_have_count(0)
                page.locator('#assemblyPanel').screenshot(path='/tmp/wheel-spacer-desktop.png')
                page.set_viewport_size({'width': 390, 'height': 844})
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                self.assertTrue(page.locator('.assembly-scroll').first.evaluate('e => e.scrollWidth <= e.clientWidth'))
                page.locator('#assemblyPanel').screenshot(path='/tmp/wheel-spacer-mobile.png')
                page.emulate_media(media='print')
                expect(page.locator('#assemblyPanel')).to_be_visible()
                page.emulate_media(media='screen')
                # Invalid/cleared input cannot leave a stale diagram visible.
                for value in ['100', '', '1e100']:
                    page.locator('#pipeDia').fill(value)
                    expect(page.locator('#assemblyPanel')).to_be_hidden()
                    expect(page.locator('#assemblySvg')).to_be_empty()
                # Avoid an unbounded DOM for an accidentally huge entry.
                page.locator('#pipeDia').fill('1000000')
                expect(page.locator('#assemblySvg .spacer')).to_have_count(1)
                expect(page.locator('#assemblySvgDesc')).to_contain_text('Individual blocks omitted')
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_standard_kits_stacked_t_screws_and_threshold(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto((ROOT / 'Calsis160WheelSpacerCalc.html').as_uri())
                # Hand-calculated examples exercise both 90 mm types, thin
                # spacers, repeated plain 90s, and stacked T spacers.
                cases = [
                    ('342.3', 90, 110, 25, {'original':[40,40,10], 'plain':[90], 'tee':[90]}),
                    ('362.3', 100, 120, 35, {'original':[40,40,20], 'plain':[90,10], 'tee':[10,90]}),
                    ('450.3', 144, 170, 80, {'original':[40,40,40,20,3,1], 'plain':[90,40,10,3,1], 'tee':[40,10,3,1,90]}),
                    ('522.3', 180, 200, 25, {'original':[40,40,40,40,20], 'plain':[90,90], 'tee':[90,90]}),
                ]
                # For 180 mm: clearance 187.5, longest allowed bolt is 200.
                for diameter, stack, full_bolt, tee_bolt, choices in cases:
                    page.locator('#pipeDia').fill(diameter)
                    expect(page.locator('#kitPanel')).to_be_visible()
                    for kit, pieces in choices.items():
                        with self.subTest(stack=stack, kit=kit):
                            page.locator(f'[data-kit="{kit}"]').click()
                            t_total = (stack // 90) * 90 if kit == 'tee' else 0
                            bolt = tee_bolt if kit == 'tee' else full_bolt
                            engagement = bolt - (stack - t_total) - 7.5
                            expect(page.locator('#boltValue')).to_have_text(f'M8 × {bolt}')
                            expect(page.locator(f'[data-kit="{kit}"]')).to_have_attribute('aria-pressed','true')
                            self.assertEqual(page.locator('#assemblySvg .spacer').evaluate_all(
                                '(items) => items.map(item => Number(item.dataset.mm))'), pieces)
                            expect(page.locator('#assemblySummary')).to_contain_text(f'{stack} mm actual stack')
                            expect(page.locator('#assemblySummary')).to_contain_text(f'{engagement:g} mm engagement')
                            self.assertLessEqual(engagement,22)
                            self.assertGreaterEqual(engagement,5)
                            if kit == 'tee':
                                expect(page.locator('#comboBody')).to_contain_text('90 mm T')
                                geometry = page.locator('#assemblySvg').evaluate('''svg => {
                                    const wheel=svg.querySelector('#wheelImage'),t=svg.querySelector('.t-spacer'),bolt=svg.querySelector('#boltShaft');
                                    const attr=(el,k)=>Number(el.getAttribute(k));
                                    return {scale:attr(wheel,'width')/63,tY:attr(t,'y'),tH:attr(t,'height'),
                                        tip:attr(bolt,'y')+attr(bolt,'height'),entry:Number(svg.dataset.threadEntry),
                                        bracketBottom:attr(wheel,'y')+attr(wheel,'height')};
                                }''')
                                self.assertAlmostEqual(geometry['tH'],90*geometry['scale'])
                                self.assertAlmostEqual(geometry['tY'],geometry['bracketBottom']+(stack-t_total)*geometry['scale'])
                                self.assertAlmostEqual(geometry['entry'],geometry['tY'])
                                self.assertAlmostEqual(geometry['tip']-geometry['tY'],engagement*geometry['scale'])
                                self.assertLess(geometry['tip'],geometry['tY']+25*geometry['scale'])
                # The 90 mm choice follows the actual rounded stack. Below that
                # threshold the original kit is used even after selecting T.
                page.locator('#pipeDia').fill('341.1')
                expect(page.locator('#kitPanel')).to_be_hidden()
                expect(page.locator('[data-kit=tee]')).to_be_disabled()
                expect(page.locator('#boltValue')).to_have_text('M8 × 110')
                expect(page.locator('#assemblySvg .t-spacer')).to_have_count(0)
                page.locator('#pipeDia').fill('341.3')
                expect(page.locator('#kitPanel')).to_be_visible()
                expect(page.locator('[data-kit="tee"]')).to_have_attribute('aria-pressed','true')
                expect(page.locator('#boltValue')).to_have_text('M8 × 25')
                page.locator('#pipeDia').fill('362.3')
                page.get_by_role('button',name='Plain 90 mm Through holes').focus()
                page.keyboard.press('Enter')
                expect(page.locator('#boltValue')).to_have_text('M8 × 120')
                page.locator('[data-kit="tee"]').click()
                for dimensions in [{'width':1000,'height':1100},{'width':390,'height':844}]:
                    page.set_viewport_size(dimensions)
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                    page.screenshot(path=f"/tmp/wheel-kits-{dimensions['width']}.png",full_page=True)
                for value in ['','100','1e100']:
                    page.locator('#pipeDia').fill(value)
                    expect(page.locator('#kitPanel')).to_be_hidden()
                    expect(page.locator('#assemblyPanel')).to_be_hidden()
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_custom_t_once_fixed_top_and_bottom_and_left_labels(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page=browser.new_page(viewport={'width':1000,'height':1100})
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto((ROOT/'Calsis160WheelSpacerCalc.html').as_uri())
                page.locator('#pipeDia').fill('562.3')  # 200 mm stack
                page.locator('[data-kit=tee]').click()
                expect(page.locator('#boltValue')).to_have_text('M8 × 45')
                expect(page.locator('#assemblySvg .t-spacer')).to_have_count(2)
                self.assertEqual(page.locator('#comboBody tr').nth(1).locator('td').all_text_contents(),
                                 ['90 mm T','2','2','12','18'])
                page.locator('[data-kit=custom]').click()
                expect(page.locator('#customTeeFields')).to_be_visible()
                page.locator('#customTeeHeight').fill('120')
                expect(page.locator('#boltValue')).to_have_text('M8 × 100')
                expect(page.locator('#assemblySvg .t-spacer')).to_have_count(1)
                self.assertEqual(page.locator('#comboBody tr').last.locator('td').all_text_contents(),
                                 ['120 mm T','1','1','6','9'])
                geometry=page.locator('#assemblySvg').evaluate('''svg=>{
                    const t=svg.querySelector('.t-spacer'),wheel=svg.querySelector('#wheelImage'),bolt=svg.querySelector('#boltShaft');
                    const a=(el,k)=>Number(el.getAttribute(k));
                    const vertical=[...t.querySelector('path').getAttribute('d').matchAll(/V ([0-9.]+)/g)].map(m=>Number(m[1]));
                    return {scale:a(wheel,'width')/63,y:a(t,'y'),height:a(t,'height'),vertical,
                        tip:a(bolt,'y')+a(bolt,'height'),entry:Number(svg.dataset.threadEntry)};
                }''')
                self.assertAlmostEqual(geometry['height'],120*geometry['scale'])
                self.assertAlmostEqual(geometry['vertical'][0],25*geometry['scale'])
                self.assertAlmostEqual(geometry['height']-geometry['vertical'][1],15*geometry['scale'])
                self.assertAlmostEqual(geometry['entry'],geometry['y'])
                self.assertAlmostEqual(geometry['tip']-geometry['y'],12.5*geometry['scale'])
                self.assertLess(geometry['tip'],geometry['y']+25*geometry['scale'])
                # No kit selector or T spacer is used below the 90 mm threshold.
                page.locator('#pipeDia').fill('312.3')  # 75 mm stack
                expect(page.locator('#kitPanel')).to_be_hidden()
                expect(page.locator('#boltValue')).to_have_text('M8 × 100')
                expect(page.locator('#assemblySvg .t-spacer')).to_have_count(0)
                page.locator('#pipeDia').fill('562.3')
                expect(page.locator('#kitPanel')).to_be_visible()
                expect(page.locator('#boltValue')).to_have_text('M8 × 100')
                # Too-short, fractional, absent or too-tall custom sizes clear
                # the old result; the same input can recover without a popup.
                for value in ['89','120.5','','201']:
                    page.locator('#customTeeHeight').fill(value)
                    expect(page.locator('#customTeeError')).to_be_visible()
                    expect(page.locator('#assemblyPanel')).to_be_hidden()
                    expect(page.locator('#comboPanel')).to_be_hidden()
                    expect(page.locator('#boltValue')).to_have_text('—')
                page.locator('#customTeeHeight').fill('120')
                expect(page.locator('#customTeeError')).to_be_hidden()
                expect(page.locator('#assemblyPanel')).to_be_visible()
                for dimensions in [{'width':1000,'height':1100},{'width':390,'height':844}]:
                    page.set_viewport_size(dimensions)
                    bounds=page.locator('#assemblySvg').evaluate('''svg=>{
                        const labels=[...svg.querySelectorAll('.engagement-label')].map(e=>e.getBoundingClientRect());
                        const spacer=svg.querySelector('.spacer').getBoundingClientRect();
                        return {labelRight:Math.max(...labels.map(r=>r.right)),spacerLeft:spacer.left};
                    }''')
                    self.assertLess(bounds['labelRight'],bounds['spacerLeft'])
                    displayed_font = page.locator('#assemblySvg .spacer-label').first.evaluate('''label => {
                        const matrix = label.getScreenCTM();
                        return parseFloat(getComputedStyle(label).fontSize) * Math.hypot(matrix.a, matrix.b);
                    }''')
                    self.assertAlmostEqual(displayed_font, 14, places=1)
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                    expect(page.locator('#assemblyExplanation, .assembly-reference')).to_have_count(0)
                    page.screenshot(path=f"/tmp/wheel-custom-final-{dimensions['width']}.png",full_page=True)
                page.locator('#pipeDia').fill('200') # stack too short for any T
                expect(page.locator('#kitPanel')).to_be_hidden()
                expect(page.locator('#boltValue')).to_have_text('M8 × 45')
                expect(page.locator('#assemblySvg .t-spacer')).to_have_count(0)
                self.assertEqual(errors,[])
            finally:
                browser.close()

    def test_sprung_top_wheels_take_twenty_millimetres_less(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto((ROOT / 'Calsis160WheelSpacerCalc.html').as_uri())
                rows = lambda: [row.locator('td').all_text_contents() for row in page.locator('#comboBody tr').all()]
                # 40 mm fixed stack: the top wheels take 20 mm of spacers plus the 20 mm spring
                # under the bracket. The bolt passes through both, so it matches the fixed wheels.
                page.locator('#pipeDia').fill('242.3')
                expect(page.locator('#boltValue')).to_have_text('M8 × 65')
                expect(page.locator('#topWheelValue')).to_have_text('20 mm stack · M8 × 65')
                expect(page.locator('#topWheelNote')).to_have_text('This is a starting point; adjustments may be needed.')
                # 6 wheels are 4 fixed + 2 sprung; 9 wheels are 6 fixed + 3 sprung.
                self.assertEqual(rows(), [['40 mm', '1', '0', '4', '6'], ['20 mm', '0', '1', '2', '3']])
                # 90 mm fixed stack: 70 mm on the top wheels.
                page.locator('#pipeDia').fill('342.3')
                expect(page.locator('#topWheelValue')).to_have_text('70 mm stack · M8 × 110')
                expect(page.locator('#topAssemblySummary')).to_have_text('20 mm spring + 70 mm actual stack · M8 × 110 · 12.5 mm engagement')
                # The drawing puts the spring directly under the bracket and the spacers below it, on one scale.
                geometry = page.locator('#topAssemblySvg').evaluate('''svg => {
                    const a = (el, k) => Number(el.getAttribute(k));
                    const wheel = svg.querySelector('#topWheelImage'), bolt = svg.querySelector('#topBoltShaft');
                    const scale = a(wheel, 'width') / 63, spacers = [...svg.querySelectorAll('.spacer')];
                    return {scale, bracketBottom: a(wheel, 'y') + 31.9 * scale, springs: svg.querySelectorAll('.spring-front').length,
                            firstSpacer: a(spacers[0], 'y'), boltHeight: a(bolt, 'height')};
                }''')
                self.assertEqual(geometry['springs'], 1)
                self.assertAlmostEqual(geometry['firstSpacer'] - geometry['bracketBottom'], 20 * geometry['scale'])
                self.assertAlmostEqual(geometry['boltHeight'], 110 * geometry['scale'])
                self.assertEqual(rows(), [['40 mm', '2', '1', '10', '15'], ['20 mm', '0', '1', '2', '3'],
                                          ['10 mm', '1', '1', '6', '9']])
                # Exactly the spring length: the top wheels need no spacers.
                page.locator('#pipeDia').fill('202.3')
                expect(page.locator('#topWheelValue')).to_have_text('0 mm stack · M8 × 45')
                # Under the spring length the fixed result stands but the top wheel may not fit.
                page.locator('#pipeDia').fill('180')
                expect(page.locator('#boltValue')).to_have_text('M8 × 35')
                expect(page.locator('#topWheelValue')).to_have_text('Sprung wheel may not fit')
                expect(page.locator('#comboWheelNote')).to_contain_text('fixed wheels only')
                expect(page.locator('#topAssemblySvg')).to_be_hidden()
                self.assertEqual(rows()[0], ['5 mm', '1', '—', '4', '6'])
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_public_page_offers_the_calsis_160_only(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                source = (ROOT / 'Calsis160WheelSpacerCalc.html').read_text(encoding='utf-8')
                systems = json.loads(re.search(r'<script id="calsis-systems" type="application/json">(.*?)</script>', source, re.S).group(1))
                self.assertEqual([system['id'] for system in systems], ['160'])
                page.goto((ROOT / 'Calsis160WheelSpacerCalc.html').as_uri() + '?system=190')
                expect(page.locator('#systemLabel')).to_have_text('CALSIS 160')
                expect(page.locator('.system-picker')).to_be_hidden()
                page.locator('#pipeDia').fill('242.3')
                expect(page.locator('#spacerSizes')).to_have_text('S = D/2 − 81.15 · Spacer sizes: 40, 20, 10, 5, 3, 1 mm')
                expect(page.locator('#comboWheelNote')).to_have_text('Totals count 4 fixed + 2 sprung wheels for 6, and 6 fixed + 3 sprung wheels for 9.')
                self.assertEqual(page.locator('.wheel-set-heading').all_inner_texts(),
                                 ['6 WHEELS\nsystem on its own', '9 WHEELS\nwith battery pack'])
                # Two M8 bolts per wheel; the fixed and sprung top wheels take the same length here.
                self.assertEqual(page.locator('#boltListItems li').all_inner_texts(),
                                 ['6 wheels, system on its own\n12 × M8 × 65', '9 wheels, with battery pack\n18 × M8 × 65'])
                # Under 20 mm the sprung top wheels may not fit, so only the fixed wheels' bolts are listed.
                page.locator('#pipeDia').fill('190')
                expect(page.locator('#boltListItems li').first).to_contain_text('8 × M8 × 40 (fixed wheels only)')
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_system_button_with_several_systems(self):
        # Private copies carry more systems in the same data block. Made-up systems stand in for them here.
        source = (ROOT / 'Calsis160WheelSpacerCalc.html').read_text(encoding='utf-8')
        public_160 = json.loads(re.search(r'<script id="calsis-systems" type="application/json">(.*?)</script>', source, re.S).group(1))[0]
        test_system = {**public_160, 'id': 'test-a', 'name': 'Test System A', 'offset': 100, 'threadDepth': 22}
        waiting_system = {**public_160, 'id': 'test-b', 'name': 'Test System B', 'picture': None, 'offset': None}
        block = '<script id="calsis-systems" type="application/json">' + json.dumps([public_160, waiting_system, test_system]) + '</script>'
        variant = ROOT / '_test-several-systems.html'
        variant.write_text(re.sub(r'<script id="calsis-systems" type="application/json">.*?</script>', lambda _: block, source, flags=re.S), encoding='utf-8')
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    address = variant.as_uri()
                    # Opens on the first system with the list closed; a system still waiting cannot be chosen.
                    page.goto(address)
                    expect(page.locator('#systemLabel')).to_have_text('CALSIS 160')
                    expect(page.locator('.system-picker')).to_be_visible()
                    expect(page.locator('#systemOptions')).to_be_hidden()
                    page.locator('#systemButton').click()
                    expect(page.locator('#systemButton')).to_have_attribute('aria-expanded', 'true')
                    self.assertEqual([option.get_attribute('data-system') for option in page.locator('.system-option').all()], ['160', 'test-b', 'test-a'])
                    expect(page.locator('.system-option[data-system="160"]')).to_have_attribute('aria-pressed', 'true')
                    expect(page.locator('.system-option[data-system="test-b"]')).to_be_disabled()
                    expect(page.locator('.system-option[data-system="test-b"]')).to_contain_text('Waiting for measurements')
                    # Resting the mouse on a card with a picture shows a larger copy below it.
                    expect(page.locator('.system-option[data-system="160"] .system-zoom')).to_be_hidden()
                    page.locator('.system-option[data-system="160"]').hover()
                    expect(page.locator('.system-option[data-system="160"] .system-zoom img')).to_be_visible()
                    page.keyboard.press('Escape')
                    expect(page.locator('#systemOptions')).to_be_hidden()

                    # A link to a system still waiting opens the first system and says why.
                    page.goto(address + '?system=test-b')
                    expect(page.locator('#systemLabel')).to_have_text('CALSIS 160')
                    expect(page.locator('#systemMessage')).to_have_text('The Test System B is waiting for measurements, so this page shows the CALSIS 160.')

                    # Choosing a system changes the formula and results, and puts it in the address.
                    page.goto(address)
                    page.locator('#systemButton').click()
                    page.locator('.system-option[data-system="test-a"]').click()
                    expect(page.locator('#systemLabel')).to_have_text('Test System A')
                    expect(page).to_have_title('Spacer & Bolt Calculator · Test System A')
                    expect(page.locator('#systemOptions')).to_be_hidden()
                    self.assertIn('system=test-a', page.url)
                    page.locator('#pipeDia').fill('240')
                    expect(page.locator('#spacerValue')).to_have_text('20.00 mm')
                    expect(page.locator('#spacerSizes')).to_have_text('S = D/2 − 100 · Spacer sizes: 40, 20, 10, 5, 3, 1 mm')
                    expect(page.locator('#boltListItems li').first).to_contain_text('12 × M8 × 45')
                    page.goto(address + '?system=test-a')
                    expect(page.locator('#systemLabel')).to_have_text('Test System A')
                    expect(page.locator('#systemMessage')).to_be_hidden()

                    # Back to the first system removes the parameter, so the plain link stays the default.
                    page.locator('#systemButton').click()
                    page.locator('.system-option[data-system="160"]').click()
                    page.locator('#pipeDia').fill('272')
                    expect(page.locator('#spacerValue')).to_have_text('54.85 mm')
                    self.assertNotIn('system=', page.url)
                    self.assertEqual(errors, [])
                finally:
                    browser.close()
        finally:
            variant.unlink()

    def test_wheel_choice_switches_offset_and_wheel_picture(self):
        # Private copies may give a system wheel options. Made-up options stand in for them here.
        source = (ROOT / 'Calsis160WheelSpacerCalc.html').read_text(encoding='utf-8')
        public_160 = json.loads(re.search(r'<script id="calsis-systems" type="application/json">(.*?)</script>', source, re.S).group(1))[0]
        with_wheels = {**public_160, 'id': 'test-wheels', 'name': 'Test Wheels', 'wheelOptions': [
            {'id': 'normal', 'name': 'Normal wheel', 'description': 'Test normal', 'offset': 100},
            {'id': 'small', 'name': 'Small wheel', 'description': 'Test small', 'offset': 96,
             'picture': 'assets/calsis-wheel/wheel-bracket.png', 'pictureHeight': 28.1}]}
        block = '<script id="calsis-systems" type="application/json">' + json.dumps([with_wheels, public_160]) + '</script>'
        variant = ROOT / '_test-wheel-options.html'
        variant.write_text(re.sub(r'<script id="calsis-systems" type="application/json">.*?</script>', lambda _: block, source, flags=re.S), encoding='utf-8')
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1000, 'height': 1100})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.goto(variant.as_uri())
                    expect(page.locator('#wheelPanel')).to_be_visible()
                    self.assertEqual([option.get_attribute('data-wheel') for option in page.locator('.wheel-option').all()], ['normal', 'small'])
                    expect(page.locator('.wheel-option[data-wheel="normal"]')).to_have_attribute('aria-pressed', 'true')
                    page.locator('#pipeDia').fill('240')
                    expect(page.locator('#spacerValue')).to_have_text('20.00 mm')
                    expect(page.locator('#spacerSizes')).to_contain_text('S = D/2 − 100 ·')
                    normal_height = float(page.locator('#wheelImage').get_attribute('height'))
                    page.locator('.wheel-option[data-wheel="small"]').click()
                    expect(page.locator('.wheel-option[data-wheel="small"]')).to_have_attribute('aria-pressed', 'true')
                    expect(page.locator('#spacerValue')).to_have_text('24.00 mm')
                    expect(page.locator('#spacerSizes')).to_contain_text('S = D/2 − 96 ·')
                    # The wheel picture is drawn at its own height (28.1 against 31.9 mm) with its bottom on the bracket seat.
                    small_height = float(page.locator('#wheelImage').get_attribute('height'))
                    scale = small_height / 28.1
                    self.assertAlmostEqual(float(page.locator('#wheelImage').get_attribute('width')) / scale, 63, places=3)
                    self.assertLess(small_height / normal_height, 1)
                    # A system without wheel options hides the choice and uses its own offset.
                    page.locator('#systemButton').click()
                    page.locator('.system-option[data-system="160"]').click()
                    expect(page.locator('#wheelPanel')).to_be_hidden()
                    expect(page.locator('#spacerSizes')).to_contain_text('S = D/2 − 81.15 ·')
                    # Coming back keeps the wheel that was chosen.
                    page.locator('#systemButton').click()
                    page.locator('.system-option[data-system="test-wheels"]').click()
                    expect(page.locator('.wheel-option[data-wheel="small"]')).to_have_attribute('aria-pressed', 'true')
                    expect(page.locator('#spacerValue')).to_have_text('24.00 mm')
                    self.assertEqual(errors, [])
                finally:
                    browser.close()
        finally:
            variant.unlink()

    def test_public_page_has_no_wheel_choice(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True)
            try:
                page = browser.new_page()
                page.goto((ROOT / 'Calsis160WheelSpacerCalc.html').as_uri())
                page.locator('#pipeDia').fill('300')
                expect(page.locator('#wheelPanel')).to_be_hidden()
                self.assertEqual(page.locator('#wheelImage').get_attribute('href'), 'assets/calsis-wheel/wheel-bracket.png')
            finally:
                browser.close()

    def test_original_reference_upload_retains_spacer_sources(self):
        with ZipFile(ROOT / 'assets/calsis-wheel/reference-images.zip') as archive:
            self.assertIn('90mm spacer.PNG', archive.namelist())
            self.assertIn('90mm spacer dimesnion .png', archive.namelist())
            self.assertIn('wheel and spacer assembly dimesnions.png', archive.namelist())


if __name__ == '__main__':
    unittest.main()
