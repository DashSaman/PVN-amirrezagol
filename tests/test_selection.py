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
    ha={}
    def switch_page(p,key):
        if p.locator('#hamburger').is_visible():p.click('#hamburger')
        p.click('#menu [data-page="'+key+'"]')
    def intercept(route):
        req=route.request
        path=req.url.removeprefix(root)
        if path in assets and req.method=='GET':
            mime,body=assets[path]
            return route.fulfill(status=200,content_type=mime,body=body)
        if path=='/action' and req.method=='POST':
            op=req.post_data_json['op']
            if op=='legacy':return route.fulfill(status=200,json=example())
            if op=='ha-intake':
                payload=req.post_data_json
                row=ha['inputs'][0]
                assert payload['confirmed'] and payload['port']==row['port'] and payload['revision']==row['revision']
                assert payload['paused']==(row.get('blocked')!='paused')
                row.update(blocked='paused' if payload['paused'] else None,revision='two' if payload['paused'] else 'one')
                return route.fulfill(status=200,json=ha)
            if op=='ha-bind':
                payload=req.post_data_json
                assert payload['confirmed'] and payload['port']==23000
                assert payload['revision']==('one' if ha['inputs'] else 'new')
                opts=payload['options']
                assert opts['strategy']=='latency' and opts['customer']=='آزمایش'
                assert opts['mirror']==opts['protected']==(width in (390,1440))
                assert opts['fast']!=opts['protected']
                assert opts['hold']==45 and opts['limitMiB']==2048 and opts['budget']==24 and opts['maxOpen']==50
                assert opts['quietFrom']==opts['quietTo']==-1 and not opts['expires']
                keys=payload['targets']
                ha['inputs']=[dict(port=23000,country='DE',streams={keys[1]:2},open=2,
                                   targets=keys,revision='one',options=opts,selected=keys[1],
                                   protected=opts['protected'],duplicates=24,migrations=2,readyStreams=2,interrupted=0,recoveryMs=34.5,
                                   lanes={k:dict(up=True,observed=1,ms=12+16*(1-i),bad=0) for i,k in enumerate(keys)},
                                   changes=1,bytes=10485760,kernelBytes=0 if opts['protected'] else 8388608,
                                   events=[dict(reason='faster',before=keys[0],after=keys[1],at=1797897600)])]
                return route.fulfill(status=200,json=ha)
            if op=='ha-reorder':
                payload=req.post_data_json
                assert payload['before']==[m['host'] for m in ha['waiting']]
                ha['waiting'].reverse()
                return route.fulfill(status=200,json=ha)
            if op=='ha-status':return route.fulfill(status=200,json=ha)
            if op in ('login','plans','reset','logout') or op.startswith('ha-'):
                return route.fulfill(status=200,json=dict(session='fixture',plans=[],items=[],hubs=[]))
        unexpected.append(req.method)
        route.abort()
    with sync_playwright() as tool:
        browser=tool.chromium.launch(headless=True,executable_path=binary,
                    args=['--no-proxy-server','--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND'])
        for width in (360,390,768,1440):
            ha=dict(running=False,inputApi=1,laneApi=1,protectCountry='DE',inputs=[],waiting=[dict(country='DE',host='192.0.2.'+str(i)) for i in [1,2]],
                    targets={'port-'+str(r['port']):{k:r[k] for k in ('port','country','fresh','mode')} for r in example()['items'][0]['routes']})
            if width in (390,1440):
                for i,t in enumerate(ha['targets'].values(),1):
                    t.update(mesh=True,mode='forward',label='ایران و رلهٔ مستقل '+str(i))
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
            p.emulate_media(reduced_motion='no-preference')
            assert p.locator('.pvFlow .moving .pvPulse').evaluate('el=>getComputedStyle(el).animationName')=='pvTravel'
            p.click('#pvMotion')
            assert p.locator('.pvFlow .moving .pvPulse').evaluate('el=>getComputedStyle(el).animationPlayState')=='paused'
            p.click('#pvMotion')
            p.locator('.pvFlowKey [data-pv-lab]').click()
            p.click('[data-pv-sim="0"]')
            assert p.locator('[data-pv-sim="1"].moving').count()==1
            if shots and width in (390,1440):p.locator('#detail').screenshot(path=shots/f'lab-{width}.png')
            p.click('[data-pv-sim="1"]');p.click('[data-pv-sim="2"]')
            assert p.locator('.pvLabNode.down').count()==3
            p.click('#closeDetail')
            switch_page(p,'links')
            p.click('[data-pv-engines]')
            def command(p=p):return p.locator('#pvEngineCommand').text_content()
            assert '--lane 10.201.0.2,10.201.0.4' in command()
            p.fill('#pvE_e1','10.201.0.1')
            assert not command() and p.locator('#pvEngineError').is_visible()
            for mode in ('tls','ssh','fixed','reverse'):
                p.select_option('#pvEngine',mode)
                assert 'engine create '+('tls' if mode=='ssh' else mode) in command()
                assert ('--via' in command())==(mode=='ssh')
            p.select_option('#pvE_transport','wsmux')
            assert '--transport wsmux' in command()
            p.fill('#pvE_host','10.0.0.2 && exit')
            assert not command()
            p.fill('#pvE_host','10.0.0.2')
            assert '--listen 10.0.0.2' in command()
            p.fill('#pvE_control','26201')
            assert not command()
            p.select_option('#pvEngine','mesh')
            assert p.locator('#detail').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            if shots and width in (390,1440):p.locator('#detail').screenshot(path=shots/f'engines-{width}.png')
            p.click('#closeDetail')
            p.click('[data-bind-new]')
            assert p.locator('#pvStrategy option').count()==5
            p.select_option('#pvStrategy','sticky')
            assert p.locator('[name=customer]').is_visible() and p.locator('[name=customer]').evaluate('el=>el.required')
            p.click('#pvLimits summary')
            p.select_option('#pvStrategy','least')
            assert not p.locator('#pvRecovery').is_visible()
            p.select_option('#pvStrategy','latency')
            p.click('#pvRecovery summary')
            p.fill('[name=hold]','45')
            p.click('#pvRecovery summary')
            p.click('#pvLimits summary')
            p.fill('[name=customer]','آزمایش')
            p.fill('[name=limitMiB]','2048')
            p.fill('[name=maxOpen]','51')
            assert p.locator('[name=maxOpen]').evaluate('el=>el.validity.rangeOverflow')
            p.fill('[name=maxOpen]','50')
            assert p.locator('[name=maxOpen]').evaluate('el=>el.validity.valid')
            p.click('#pvLimits summary')
            p.click('#pvMore')
            p.select_option('[data-route-index="1"]','port-21002')
            if width in (390,1440):
                p.check('#pvProtect')
                p.check('#pvMirror')
                assert not p.locator('[name=fast]').is_visible()
            assert p.locator('#detail').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            if shots and width in (390,1440):p.locator('#detail').screenshot(path=shots/f'input-{width}.png')
            p.check('#pvAgree');p.click('#pvInputForm [type=submit]')
            p.wait_for_selector('.pvLane.live')
            assert p.locator('.pvLanes').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            if shots and width in (390,1440):
                p.wait_for_selector('#toast',state='hidden')
                p.locator('.pvBindings').screenshot(path=shots/f'lanes-{width}.png')
            for label in ('ادامهٔ پذیرش','توقف پذیرش تازه'):
                p.once('dialog',lambda dialog:dialog.accept())
                p.click('[data-pv-intake]')
                p.locator('[data-pv-intake]').filter(has_text=label).wait_for()
                assert ha['inputs'][0]['open']==2
            p.click('[data-pv-clients]')
            with p.expect_download() as save:p.click('[data-pv-config]')
            import json
            cfg=json.loads(save.value.path().read_text(encoding='utf-8'))
            assert cfg==dict(format='pvnetwork-local-v1',host='127.0.0.1',port=23000,
                             protocol='tcp' if width in (390,1440) else 'socks5',scope='panel-host',expires=None)
            p.click('#closeDetail')
            p.click('[data-pv-history]')
            assert p.locator('.pvEvent strong').last.inner_text()=='تأخیر کمتر'
            with p.expect_download() as save:p.click('[data-pv-download]')
            import json
            report=save.value.path().read_text(encoding='utf-8')
            assert json.loads(report)['events'][0]['to']==2
            assert 'آزمایش' not in report and 'port-' not in report and 'customer' not in report
            p.click('#closeDetail')
            p.click('[data-bind-edit="23000"]')
            assert p.locator('#pvStrategy').input_value()=='latency'
            assert p.locator('#pvProtect').is_checked()==p.locator('#pvMirror').is_checked()==(width in (390,1440))
            assert ha['inputs'][0]['targets']==['port-21001','port-21002']
            p.click('[data-swap="1"]')
            assert p.locator('[data-route-index="0"]').input_value()=='port-21002'
            p.click('[data-swap="1"]')
            p.select_option('[data-route-index="0"]','port-21003')
            p.check('#pvAgree');p.click('#pvInputForm [type=submit]')
            p.wait_for_selector('#detail',state='hidden')
            assert ha['inputs'][0]['targets']==['port-21003','port-21002']
            switch_page(p,'ingress')
            p.click('[data-promote="1"]')
            p.wait_for_function("document.querySelector('.pvPeer bdi').textContent.includes('192.0.2.2')")
            assert not p.evaluate('document.documentElement.scrollWidth>innerWidth')
            if shots and width in (390,1440):p.locator('.pvCluster').screenshot(path=shots/f'iran-{width}.png')
            p.click('[data-pv-join]');p.click('[data-pv-create]')
            assert p.locator('#edge_host').is_visible()
            p.click('#closeSetup')
            p.wait_for_selector('#setup',state='hidden')
            switch_page(p,'home')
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
