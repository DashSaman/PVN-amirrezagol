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
    dash=files['Setup/dashboard.js'].decode()
    start=dash.index('  if(!list.length) return ' + chr(96) + '<section class="block empty">')
    replace('dashboard.js',dash[start:dash.index('  const unique=',start)],"  if(!list.length) return pvFirstRun(page);\n")
    replace('console.js',"function pilotPanel(items){",read('onboarding.js')+'\nfunction pilotPanel(items){')
    files['Setup/app.css'] += b'\n' + read('onboarding.css').encode()
