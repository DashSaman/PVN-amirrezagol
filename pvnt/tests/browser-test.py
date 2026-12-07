#!/usr/bin/env python3
"""Real loopback UI test; never disable the product CSP."""
import json, tempfile, pathlib, socket, subprocess, time, urllib.request, os, threading
from playwright.sync_api import sync_playwright, expect
root=pathlib.Path(__file__).resolve().parents[1]
def free():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
with tempfile.TemporaryDirectory() as td:
    td=pathlib.Path(td);pki=td/'pki';subprocess.run([root/'scripts/make-pki.sh',pki],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    ports=set()
    while len(ports)<7:ports.add(free())
    gp,sp,*listen=ports
    def tls(n):return dict(ca=str(pki/'ca.crt'),cert=str(pki/(n+'.crt')),key=str(pki/(n+'.key')),timeout_seconds=1,max_connections=64)
    procs=[]
    def run(name,c):
        f=td/(name+'.json');f.write_text(json.dumps(c));procs.append(subprocess.Popen([root/'pvnt-linux-amd64','run','-config',f],env={**os.environ,'PVNT_PANEL_TOKEN':'x'*32},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
    sink=socket.socket()
    try:
        sink.bind(('127.0.0.1',0));sink.listen(64);sinkport=sink.getsockname()[1]
        def accept():
            while True:
                try:c,_=sink.accept();c.close()
                except OSError:return
        threading.Thread(target=accept,daemon=True).start()
        run('gateway',dict(role='gateway',listen=f'127.0.0.1:{gp}',services={'echo':f'127.0.0.1:{sinkport}'},**tls('gateway-1')))
        countries=['DE','TR','FI','US'];ends=[dict(id=x.lower()+'-local-test',country=x,address=f'127.0.0.1:{gp}',server_name='gateway-1') for x in countries];routes=[dict(id=x,country=x,endpoint_ids=[ends[i]['id']],listen=f'127.0.0.1:{listen[i]}',service='echo') for i,x in enumerate(countries)];routes.append(dict(id='AUTO',country='AUTO',endpoint_ids=[x['id'] for x in ends],listen=f'127.0.0.1:{listen[4]}',service='echo'))
        run('edge',dict(role='edge',endpoints=ends,routes=routes,status_listen=f'127.0.0.1:{sp}',policy_state_file=str(td/'policies.json'),health_seconds=1,**tls('edge')))
        url=f'http://127.0.0.1:{sp}'
        for _ in range(50):
            try:
                with urllib.request.urlopen(url+'/status',timeout=.5):pass
                break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('loopback panel not ready')
        with sync_playwright() as pw:
            launch={"headless":True}
            if os.environ.get("PVNT_CHROMIUM_PATH"):launch["executable_path"]=os.environ["PVNT_CHROMIUM_PATH"]
            browser=pw.chromium.launch(**launch)
            page=browser.new_page(viewport={'width':1400,'height':1000},device_scale_factor=1)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            response=page.goto(url)
            assert response and response.ok
            csp=response.headers.get('content-security-policy','')
            assert "script-src 'self'" in csp and 'unsafe-eval' not in csp
            expect(page.locator('#status')).to_contain_text('LIVE',timeout=20000)
            def hold():
                r=page.request.get(url+'/status');assert r.ok
                return next(x['policy']['hold_seconds'] for x in r.json() if x['id']=='DE')
            previous=hold();assert previous!=180
            assert page.request.post(url+'/api/policy',data={}).status==401
            page.locator('[data-tab=settings]').click();page.locator('#group').select_option('DE')
            page.locator('#hold_seconds').fill('180');page.locator('#token').fill('x'*32);page.locator('#apply').click()
            expect(page.locator('#message')).to_contain_text('اعمال و ذخیره شد')
            assert hold()==180
            assert json.loads((td/'policies.json').read_text())['DE']['hold_seconds']==180
            page.on('dialog',lambda dialog:dialog.accept())
            page.locator('#token').fill('x'*32);page.locator('#rollback').click()
            expect(page.locator('#message')).to_contain_text('بازگردانی شدند')
            assert hold()==previous
            assert json.loads((td/'policies.json').read_text())['DE']['hold_seconds']==previous
            page.locator('[data-tab=network]').click();expect(page.locator('#routes .route')).to_have_count(5)
            page.locator('[data-tab=doctor]').click()
            expect(page.locator('#diagnostics').filter(has_text='هشدار').or_(page.locator('#diagnostics .event')).first).to_be_visible(timeout=20000)
            page.locator('[data-tab=overview]').click();expect(page.locator('#overview-routes .destination')).to_have_count(5)
            page.locator('#theme').click();expect(page.locator('html')).to_have_class('light');page.locator('#theme').click()
            output=pathlib.Path(os.environ.get('PVNT_BROWSER_EVIDENCE','/tmp'));output.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(output/'dashboard.png'),full_page=True)
            page.set_viewport_size({'width':390,'height':844})
            assert page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
            page.screenshot(path=str(output/'dashboard-mobile.png'),full_page=True)
            assert not errors,errors;browser.close()
        print('PASS Chromium: live loopback UI, strict CSP, unauthenticated write rejection, persisted policy apply and rollback, mobile layout.')
    finally:
        sink.close()
        for p in procs:p.terminate()
        for p in procs:
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
