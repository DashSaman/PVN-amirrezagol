function pvFirstRun(where){
  const pool=where==='cluster';
  return `<section class="block pvWelcome" aria-labelledby="pvWelcomeTitle">
    <div class="pvIntro"><div>
      <span class="pvEyebrow">${icon('network')} راه‌اندازی از همین پنل</span>
      <h2 id="pvWelcomeTitle">${pool?'اولین کلاستر را بسازید':'اتصال بین سرورها'}</h2>
      <p>${pool?'دو تا چهار خروجی از یک کشور انتخاب کنید.':'یک سرور ایران و یک خروجی کافی است. برای مسیر پشتیبان، خروجی دیگری از همان کشور اضافه کنید.'}</p>
      <div class="pvStart"><button type="button" class="primary" data-create="${pool?'pool':'single'}">${icon('plus')}${pool?'ساخت کلاستر':'ساخت تونل'}</button>${pool?'':'<button type="button" class="secondary" data-create="pool">ساخت کلاستر خروجی</button>'}</div>
    </div>
    <div class="pvConnect" aria-hidden="true">
      <svg viewBox="0 0 360 180" fill="none">
        <g stroke="currentColor" stroke-width="2">
          <path d="M296 90H235C184 90 186 41 133 41H64"/><path opacity=".6" d="M296 90H235C184 90 186 139 133 139H64"/>
          <path class="pvPacket" d="M296 90H235C184 90 186 41 133 41H64"/>
          <path class="pvPacket pvStandby" d="M296 90H235C184 90 186 139 133 139H64"/>
        </g>
        ${[[296,90],[64,41],[64,139]].map(([x,y],i)=>`<g transform="translate(${x} ${y})" class="${i===2?'pvAlt':''}"><circle r="31"/><circle r="24"/><path d="M-11-11h22v9h-22zM-11 2h22v9h-22zM4-6h3M4 7h3"/></g>`).join('')}
      </svg><div class="pvDiagramLabels"><span>ورودی ایران</span><span>خروجی و پشتیبان</span></div>
    </div></div>
    <ol class="pvHow"><li><b>۱</b><div><strong>انتخاب سرورها</strong><p>آدرس، کاربر و پورت SSH هر سرور را مشخص کنید.</p></div></li>
    <li><b>۲</b><div><strong>بررسی اتصال</strong><p>اثر انگشت را تطبیق دهید و مجوز ایران و پورت‌های آزاد را بررسی کنید.</p></div></li>
    <li><b>۳</b><div><strong>تأیید و نصب</strong><p>پنل دو سمت را نصب می‌کند و نتیجهٔ آزمون مسیر را نشان می‌دهد.</p></div></li></ol></section>`;
}

// Pull host metadata only from authenticated plans. No passwords or trust decisions are reused.
function pvSavedServers(){
  if(!session||demo||!plans.length)return;
  for(const node of $('nodes').querySelectorAll('fieldset')){
    const edge=node.id==='edge', records=new Map();
    for(const plan of plans)for(const [role,site] of Object.entries(plan.topology?.sites||{})){
      if((role==='edge')!==edge||!site?.host||!site.user||!Number.isInteger(site.port))continue;
      records.set(`${site.user}@${site.host}:${site.port}`,site);
    }
    if(!records.size)continue;
    const label=document.createElement('label'),select=document.createElement('select');
    label.className='pvReuse';label.append('انتخاب از طرح‌های قبلی');
    select.dir='ltr';select.add(new Option('ورود دستی',''));select.setAttribute('aria-label','انتخاب سرور ذخیره‌شده برای '+nameOf(node.id));
    const keyOf=()=>['user','host','port'].map(k=>field(node.id,k).value);
    const sync=()=>{const [u,h,p]=keyOf();const v=`${u}@${h}:${p}`;select.value=records.has(v)?v:''};
    for(const key of records.keys())select.add(new Option(key,key));
    select.onchange=()=>{
      const site=records.get(select.value)||{host:'',user:'root',port:22};
      for(const k of ['host','user','port'])field(node.id,k).value=site[k];
      smallMap();
    };
    for(const k of ['host','user','port'])field(node.id,k).addEventListener('input',sync);
    sync(); label.append(select); node.querySelector('.nodeInputs').before(label);
  }
}
