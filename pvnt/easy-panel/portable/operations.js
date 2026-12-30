// Event codes and numbers only. No raw terminal, request payloads, or remote logs.
(()=>{
  const names={login:'ورود مدیر',logout:'خروج',identify:'دریافت اثر انگشت',preflight:'پیش‌بررسی',apply:'نصب',test:'آزمون مسیر','ha-add':'افزودن عضو','ha-start':'شروع کلاستر','ha-stop':'توقف کلاستر','bot-change':'تغییر از تلگرام','ha-intake':'وضعیت پذیرش ورودی','ha-renew':'تمدید اعتبار ورودی','ha-attach':'ثبت تونل','ha-detach':'جداسازی تونل','ha-bind':'انتخاب مسیر','ha-unbind':'حذف ورودی','ha-reorder':'تغییر اولویت','ha-trial':'آزمون پشتیبان',continuity:'آزمون تداوم محلی','ha-remove':'حذف عضو'};
  const dialog=document.createElement('dialog');
  dialog.id='pvOps';dialog.setAttribute('aria-labelledby','opsTitle');
  dialog.innerHTML=`<div class="dialogHead"><h2 id="opsTitle">سلامت پنل و رویدادها</h2><button class="secondary" id="opsClose">بستن</button></div>
    <p>نسخهٔ رایگان پیوی نتورک · Community</p><div id="pvVitals" role="status"></div>
    <details class="pvTest"><summary>تلگرام و مدیریت دسترسی</summary><p id="pvBotState"></p><p>برای اتصال حساب در پایانهٔ خصوصی از <bdi>sudo pvnetwork bot enable</bdi> استفاده کنید. نقش مشاهده‌گر فقط گزارش می‌بیند. مدیر پس از تأیید در چت خصوصی می‌تواند مسیر، تمدید و سقف مصرف هر ورودی را تغییر دهد. با <bdi>/alerts</bdi> هشدار شخصی را فعال و با <bdi>/doctor</bdi> سلامت مسیرها را بررسی کنید. برای لغو مجوز <bdi>sudo pvnetwork bot disable</bdi> را اجرا کنید.</p><p id="pvWatchState"></p></details>
    <section class="pvTest"><h3>آزمون حفظ اتصال روی دو مسیر محلی</h3>
    <p>دو تونل و یک رلهٔ mTLS موقت روی این میزبان ساخته می‌شوند. هر مسیر یک بار قطع می‌شود. در آزمایش دوم هم از دست رفتن تأیید دریافت را بررسی می‌کنیم. هیچ تونل فعالی تغییر نمی‌کند.</p>
    <button type="button" class="secondary" id="pvContinuity">اجرای آزمون محلی</button><p id="pvVerdict" role="status"></p></section>
    <div class="dialogHead"><h3>آخرین عملیات</h3><button class="secondary" id="opsRefresh">تازه‌سازی</button></div>
    <div id="pvEvents"></div><p>برای پشتیبان‌گیری رمزگذاری‌شده روی سرور، <bdi>sudo pvnetwork backup</bdi> را اجرا کنید.</p>`;
  document.body.append(dialog);
  $('opsClose').onclick=()=>dialog.close();
  async function load(){
    $('opsRefresh').disabled=true;
    try{
      const data=await direct('operations');
      if(!dialog.open||!session)return;
      $('pvBotState').textContent='ربات مدیریت · '+({off:'خاموش',online:'متصل',error:'دریافت پیام ناموفق بود'}[data.bot]||'در انتظار وضعیت');
      $('pvWatchState').textContent='هشدار تلگرام · '+({off:'خاموش',idle:'پیکربندی شده',ok:'آخرین ارسال موفق بود',failed:'آخرین ارسال ناموفق بود'}[data.alerts]||'نامشخص')+' · تنظیم از ترمینال با sudo pvnetwork alerts enable';
      $('pvVitals').innerHTML=[['حافظهٔ فرایند',data.rss_mib,'MiB'],['زمان کل پردازنده',data.cpu_seconds,'s'],['مدت فعالیت',data.uptime,'s'],['دیسک آزاد',data.disk_free_mib,'MiB']].map(([label,n,unit])=>`<div><small>${label}</small><strong dir="ltr">${Number(n)} ${unit}</strong></div>`).join('');
      $('pvEvents').innerHTML=data.events.map(([t,key,status])=>`<div><span>${esc(names[key]||'عملیات')}</span><bdi>${esc(new Date(Number(t)*1000).toLocaleString('fa-IR',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}))}</bdi><strong class="${status===200?'ok':'uncertain'}">${status===200?'موفق':'خطا '+Number(status)}</strong></div>`).join('')||'رویدادی ثبت نشده است.';
    }catch{ $('pvVitals').textContent='اطلاعات وضعیت در دسترس نیست.' }
    finally{$('opsRefresh').disabled=false}
  }
  $('pvContinuity').onclick=async()=>{
    const button=$('pvContinuity'),out=$('pvVerdict');
    button.disabled=true;out.textContent='بررسی رفت‌وبرگشت روی دو مسیر آزمایشی…';
    try{
      const data=await direct('continuity',{confirmed:true});
      if(!dialog.open||!session)return;
      if(!data.verified||data.scope!=='loopback')throw new Error('نتیجهٔ معتبر دریافت نشد.');
      out.textContent=`موفق · ${fa(data.rounds)} رفت‌وبرگشت روی همان اتصال، ${fa(data.eachWay)} بایت در هر جهت. ${fa(data.switches)} بار تغییر مسیر و جلوگیری از ${fa(data.duplicatesSuppressed)} تحویل تکراری. زمان رفت‌وبرگشت پس از قطع هر مسیر به میلی‌ثانیه  ${data.resumeMs.map(n=>Number(n).toLocaleString('fa-IR')).join(' و ')}. تعداد اتصال به مقصد در تمام آزمون اول یک عدد بود. نتیجه فقط مربوط به همین میزبان است.`;
      await load();
    }catch(e){out.textContent=e.message}
    finally{button.disabled=false}
  };
  $('opsRefresh').onclick=load;
  $('opsOpen').onclick=()=>{toggleNav(false);dialog.showModal();load()};
  dialog.onclose=()=>{$('pvVerdict').textContent='';$('pvWatchState').textContent='';$('pvBotState').textContent='';$('pvVitals').replaceChildren();$('pvEvents').replaceChildren()};
})();
