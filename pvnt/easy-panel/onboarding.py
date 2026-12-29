"""Shared web assets for the project build and independently checked base archives."""
from pathlib import Path

def apply(files):
    folder = Path(__file__).resolve().parent
    def read(name):
        return (folder / name).read_text(encoding="utf-8-sig")
    def replace(name, old, new, count=1):
        key = "Setup/" + name
        source = files[key].decode()
        if source.count(old) != count:
            raise ValueError(f"unrecognized {name}")
        files[key] = source.replace(old,new).encode()

    replace("index.html", 'PVNT | مدیریت تونل‌ها','پیوی نتورک | مدیریت تونل‌ها')
    replace("index.html", '</svg>PVNT</div>', '</svg><span dir="rtl" class="pvWordmark">پیوی نتورک</span></div>',2)
    replace("index.html", '<h1 id="pageTitle">','<span class="pvMobileLogo">پیوی نتورک</span><h1 id="pageTitle">')
    replace("index.html", 'سرور ایران را در چهار مرحله به سرور خارج وصل کنید.',
            'مشخصات سرورها را وارد کنید. قبل از نصب، پورت‌ها و نتیجهٔ بررسی را می‌بینید.')
    replace("app.js", "  smallMap();\n}\nfunction startWizard", "  pvSavedServers();\n  smallMap();\n}\nfunction startWizard")
    offer='id="haAdd">افزودن به کلاستر ایران</button></div>'
    replace('index.html',offer,offer+'''<div hidden id="pvOffer"><label class="check"><input type="checkbox" id="pvConsent">نشست این طرح در حافظهٔ پنل برای ورودی‌های جدید باز بماند.</label><button type="button" class="secondary" disabled id="pvAttach">افزودن به مسیرهای قابل انتخاب</button></div>''')
    replace('app.js',"  $('haConsent').checked=false;", """  $('haConsent').checked=false;
  $('pvOffer').hidden=demo||!existing||!hubState?.laneApi||page==='ingress';
  $('pvConsent').checked=false;
  $('pvAttach').disabled=true;""")
    replace('ingress.js',"  if(!hubState.running||$('detail').open||hubReading||hubBusy||demo||!session||page!=='ingress'||document.hidden||$('setup').open)return;",
            """  const view=page;
  const visible=(view==='ingress'&&hubState.running)||(['links','home'].includes(view)&&hubState.inputs?.length);
  if(!visible||$('detail').open||hubReading||hubBusy||demo||!session||document.hidden||$('setup').open)return;""")
    replace('ingress.js',"if(!hubBusy&&page==='ingress'&&!$('setup').open&&prev!==JSON.stringify(fresh))",
            "if(!hubBusy&&page===view&&!$('setup').open&&!$('detail').open&&prev===JSON.stringify(hubState)&&prev!==JSON.stringify(fresh))")
    dash=files['Setup/dashboard.js'].decode()
    start=dash.index('  if(!list.length) return ' + chr(96) + '<section class="block empty">')
    replace('dashboard.js',dash[start:dash.index('  const unique=',start)],"  if(!list.length) return pvFirstRun(page);\n")
    replace('console.js',"function pilotPanel(items){",read('onboarding.js')+'\nfunction pilotPanel(items){')
    files['Setup/app.css'] += b'\n' + read('onboarding.css').encode()
