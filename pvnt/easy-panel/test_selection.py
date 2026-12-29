"""Offline UI regression test for an integrated Easy Linux ZIP. Requires Playwright."""
import argparse
from pathlib import Path
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

def example():
    rows=[]
    for i,(rtt,jitter,loss,mode) in enumerate([
        (57,8,.01,'best-path'), (84,2,0,'active-standby'),
        (71,4,.02,'active-active'), (12,1,0,'single')]):
        ok=i!=3
        paths=1 if mode=='single' else 2
        details=[dict(number=j+1,country='DE',fresh=ok,selected=j==0,recent=ok,
                      jitter=jitter,rtt=rtt+j,loss=loss) for j in range(paths)]
        rows.append(dict(country='DE',port=21001+i,mode=mode,socks5=True,
                         connections=6+i,opened=19+i,paths=paths,healthy=paths if ok else 0,
                         details=details,fresh=ok,rtt=rtt,jitter=jitter,loss=loss))
    return dict(items=[dict(name='pvnt.service',version='1.0.0-rc.16',state='observed',
                            observed=1797897600000,routes=rows)])

def test_bundle(bundle,binary=None,shots=None):
    if shots:shots.mkdir(exist_ok=True,parents=True)
    types={'.html':'text/html','.js':'application/javascript','.css':'text/css','.woff2':'font/woff2'}
    with ZipFile(bundle) as z:
        assets={('/' if key=='Setup/index.html' else '/'+key[6:]):(types[Path(key).suffix],z.read(key))
                for key in z.namelist() if key.startswith('Setup/') and Path(key).suffix in types}
    root='https://panel.test'
    unexpected=[]
    def intercept(route):
        req=route.request
        path=req.url.removeprefix(root)
        if path in assets and req.method=='GET':
            mime,body=assets[path]
            return route.fulfill(status=200,content_type=mime,body=body)
        if path=='/action' and req.method=='POST':
            op=req.post_data_json['op']
            if op=='legacy':return route.fulfill(status=200,json=example())
            if op in ('login','plans','reset','logout') or op.startswith('ha-'):
                return route.fulfill(status=200,json=dict(session='fixture',plans=[],items=[],hubs=[]))
        unexpected.append(req.method)
        route.abort()
    with sync_playwright() as tool:
        browser=tool.chromium.launch(headless=True,executable_path=binary,
                    args=['--no-proxy-server','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND'])
        for width in (360,390,768,1440):
            p=browser.new_page(viewport=dict(width=width,height=920),service_workers='block',reduced_motion='reduce')
            p.route('**/*',intercept)
            p.on('pageerror',lambda err:unexpected.append(str(err)))
            p.set_default_timeout(6000)
            p.goto(root+'/')
            assert p.locator('.pvRow').count()==0
            p.fill('#username','fixture')
            p.fill('#password','local-fixture')
            p.click('#signGo')
            p.wait_for_selector('.pvRow')
            p.select_option('#pvOrder','rtt')
            assert p.locator('.pvRow').last.get_attribute('data-inspect')=='21004'
            for key,first in [('rtt',21001),('jitter',21002),('loss',21002)]:
                p.select_option('#pvOrder',key)
                assert p.locator('.pvRow').first.get_attribute('data-inspect')==str(first)
            for i in [1,2,3]:
                p.click(f'[data-pick="2100{i}"]')
                assert p.locator('#pvCompare').is_disabled()==(i==1)
            assert p.locator('[data-pick="21004"]').is_disabled()
            p.click('#pvCompare')
            assert p.locator('.pvCompareCol').count()==3
            assert p.locator('.pvLowest').count()==3
            assert p.locator('#detail').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            if shots and width==1440:p.locator('#detail').screenshot(path=shots/'comparison.png')
            p.click('[data-use="21002"]')
            assert p.locator('#pvSelection [data-copy-entry="21002"]').is_visible()
            p.click('#pvReset')
            p.click('#pvAdvisor')
            for goal,mode in [('simple','single'),('latency','best-path'),('capacity','active-active'),('continuity','active-standby')]:
                p.click('[data-intent='+goal+']')
                assert p.locator('#pvDecision').get_attribute('data-mode')==mode
            if shots and width==1440:p.locator('#detail').screenshot(path=shots/'advisor.png')
            p.click('#pvAdopt')
            assert p.locator('#strategy').input_value()=='active-standby'
            p.click('#addGateway')
            p.fill('#gateway3_host','203.0.113.17')
            p.click('[data-method=active-active]')
            p.fill('#gateway3_weight','37')
            p.click('[data-method=best-path]')
            p.click('[data-delete="2"]')
            p.click('[data-method=single]')
            p.click('[data-method=active-active]')
            assert p.locator('#gateway2_host').input_value()=='203.0.113.17'
            assert p.locator('#gateway2_weight').input_value()=='37'
            assert p.locator('#setup').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            assert not unexpected,unexpected
            p.close()
            print('PASS offline selection',width)
        browser.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('--browser')
    parser.add_argument('--shots',type=Path)
    args=parser.parse_args()
    test_bundle(args.bundle,args.browser,args.shots)
