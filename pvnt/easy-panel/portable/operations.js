// Event codes and numbers only. No raw terminal, request payloads, or remote logs.
(()=>{
  const names={login:'ورود مدیر',logout:'خروج',identify:'دریافت اثر انگشت',preflight:'پیش‌بررسی',apply:'نصب',test:'آزمون مسیر','ha-add':'افزودن عضو','ha-start':'شروع کلاستر','ha-stop':'توقف کلاستر','ha-bind':'انتخاب مسیر','ha-unbind':'حذف ورودی','ha-reorder':'تغییر اولویت','ha-trial':'آزمون پشتیبان','ha-remove':'حذف عضو'};
  const dialog=document.createElement('dialog');
  dialog.id='pvOps';dialog.setAttribute('aria-labelledby','opsTitle');
  dialog.innerHTML=`<div class="dialogHead"><h2 id="opsTitle">سلامت پنل و رویدادها</h2><button class="secondary" id="opsClose">بستن</button></div>
    <p>نسخهٔ رایگان پیوی نتورک · Community</p><div id="pvVitals" role="status"></div>
    <div class="dialogHead"><h3>آخرین عملیات</h3><button class="secondary" id="opsRefresh">تازه‌سازی</button></div>
    <div id="pvEvents"></div><p>برای پشتیبان‌گیری رمزگذاری‌شده روی سرور، <bdi>sudo pvnetwork backup</bdi> را اجرا کنید.</p>`;
  document.body.append(dialog);
  $('opsClose').onclick=()=>dialog.close();
  async function load(){
    $('opsRefresh').disabled=true;
    try{
      const data=await direct('operations');
      if(!dialog.open||!session)return;
      $('pvVitals').innerHTML=[['حافظهٔ فرایند',data.rss_mib,'MiB'],['زمان کل پردازنده',data.cpu_seconds,'s'],['مدت فعالیت',data.uptime,'s'],['دیسک آزاد',data.disk_free_mib,'MiB']].map(([label,n,unit])=>`<div><small>${label}</small><strong dir="ltr">${Number(n)} ${unit}</strong></div>`).join('');
      $('pvEvents').innerHTML=data.events.map(([t,key,status])=>`<div><span>${esc(names[key]||'عملیات')}</span><bdi>${esc(new Date(Number(t)*1000).toLocaleString('fa-IR',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}))}</bdi><strong class="${status===200?'ok':'uncertain'}">${status===200?'موفق':'خطا '+Number(status)}</strong></div>`).join('')||'رویدادی ثبت نشده است.';
    }catch{ $('pvVitals').textContent='اطلاعات وضعیت در دسترس نیست.' }
    finally{$('opsRefresh').disabled=false}
  }
  $('opsRefresh').onclick=load;
  $('opsOpen').onclick=()=>{toggleNav(false);dialog.showModal();load()};
  dialog.onclose=()=>{$('pvVitals').replaceChildren();$('pvEvents').replaceChildren()};
})();
