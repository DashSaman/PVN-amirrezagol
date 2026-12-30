"""Build the owner's free Linux edition separately from the Studio integration."""
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(name):
    return (HERE/name).read_text(encoding="utf-8-sig").encode()

def assemble(data):
    def edit(path, old, new):
        key='Setup/'+path
        if data[key].count(old.encode())!=1:
            raise ValueError(f'Unexpected source in {key}: {old[:34]}')
        data[key]=data[key].replace(old.encode(),new.encode())

    for name in ('continuity.py','resume.py','protect.py','stream_lab.py','alerts.py','fabric.py','carriers.py','bot.py'):
        data['Setup/'+name]=read(name)
    edit('console.py','        http.wizard=wizard','        http.wizard=wizard\n        import bot\n        bot.start(wizard.hubs,server.LOCK)')
    data['Setup/edition.py']=read('edition.py')
    data['Setup/operations.py']=read('operations.py')
    data['Setup/second_factor.py']=read('second_factor.py')
    data['recovery.py']=read('recovery.py')
    # Only Community's own management policy is distributed here.
    src=data['Setup/engine.py'].decode()
    edit('engine.py',src[src.index('def license_status_source():'):src.index('class Pair:')],'import edition\n\n\n')
    edit('engine.py',src[src.index('    def _licensed(self):'):src.index('    def _invoke(')],
         "    def _licensed(self):\n        return edition.current().deployment()\n\n")
    edit('engine.py','مجوز این سرور ایران معتبر نیست؛ تمدید در دسترس است.','ایجاد تونل در این طرح فعال نیست.')
    edit('app.js',"const licenses={valid:", "const licenses={community:'رایگان · Community',valid:")
    edit('app.js','مجوز ایران','نسخهٔ پنل')
    edit('app.js','مجوز مدیریت سرور ایران را در Studio ثبت یا تمدید کنید. نصب متوقف است.','امکان نصب برای این طرح وجود ندارد.')
    edit('app.js','منابع، مجوز و پورت‌ها','منابع و پورت‌ها')
    edit('index.html','سرور ایران به مجوز معتبر مدیریت نیاز دارد.','نسخهٔ Community برای ایجاد تونل رایگان است.')
    edit('index.html','بررسی دوبارهٔ مجوز و پورت‌ها','بررسی دوبارهٔ ظرفیت و پورت‌ها')
    edit('index.html','<button id="signOut">','<button id="opsOpen"><i data-icon="shield"></i>سلامت و رویدادها</button><button id="signOut">')
    edit('index.html','PVNT Easy · نسخهٔ آزمایشی','Community · پیش‌نمایش رایگان')
    edit('console.js','و مجوز ایران و پورت‌های آزاد را بررسی کنید.','و ظرفیت و پورت‌های آزاد را بررسی کنید.')
    edit('console.js','  if(!rows.length)return notice+fallback+',
         "  if(!rows.length&&!notice&&!fallback&&!plans.length&&page==='home')return '';\n  if(!rows.length)return notice+fallback+")
    edit('console.js','    </div>\n    <div class="pvConnect"', '''      ${where==='home'?'<button type="button" class="plain" id="pvAdvisor">راهنمای انتخاب تونل</button>':''}
    </div>
    <div class="pvConnect"''')
    data['Setup/console.js']+=b'\n;'+read('operations.js')
    data['Setup/app.css']+=b'\n'+read('operations.css')
    edit('server.py','import bindings\n','import bindings, edition, operations, second_factor, continuity\n')
    edit('server.py',"        if not linux.check_login(data.get('username'),data.get('password')):",
        """        if not linux.check_login(data.get('username'),data.get('password')) or not second_factor.accepted(
                data.get('otp'),linux.seal(),linux.os.environ['STATE_DIRECTORY']):""")
    edit('server.py','نام کاربری یا رمز عبور درست نیست.','نام کاربری، رمز یا کد دومرحله‌ای معتبر نیست.')
    edit('index.html','<p role="alert" id="signAlert"', '''<details id="otpGroup"><summary>ورود دومرحله‌ای · 2FA</summary>
      <label>کد ۶ رقمی<input type="text" id="pvOtp" dir="ltr" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}"></label></details>
      <p role="alert" id="signAlert"''')
    edit('console.js',"const data=await direct('login',{username:$('username').value.trim(),password});",
         """const otp=$('pvOtp').value;$('pvOtp').value='';
    const data=await direct('login',{username:$('username').value.trim(),password,otp});""")
    edit('server.py','        self.send_response(status)',"""        if getattr(self,'audit_op',None):
            try: operations.record(self.audit_op,status)
            except OSError: pass
            self.audit_op=None
        self.send_response(status)""")
    edit('server.py',"                if op=='login': return self.login(data)",
         """                if op=='login':
                    self.audit_op=op
                    return self.login(data)""")
    edit('server.py',"                if op=='logout':","""                self.audit_op=op
                if op=='operations':
                    return self.reply(200,operations.snapshot())
                if not edition.permit(op):
                    return self.reply(403,{'error':'این امکان در طرح فعلی فعال نیست.'})
                if op=='continuity':
                    if data.get('confirmed') is not True:
                        return self.reply(400,{'error':'اجرای آزمایش را تأیید کنید.'})
                    result=continuity.run()
                    if result is None:
                        return self.reply(429,{'error':'با فاصلهٔ ۱۰ ثانیه آزمایش کنید.'})
                    return self.reply(200,result)
                if op=='logout':""")
