(() => {
 const faToEn=s=>String(s).replace(/[۰-۹]/g,d=>"۰۱۲۳۴۵۶۷۸۹".indexOf(d)).replace(/[٠-٩]/g,d=>"٠١٢٣٤٥٦٧٨٩".indexOf(d));
 document.querySelectorAll('[data-consultation-submit]').forEach(button=>button.addEventListener('click',()=>{
  const form=document.getElementById(button.dataset.consultationSubmit); if(!form)return;
  const result=document.getElementById(form.id==='home-consultation-form'?'home-consultation-result':'page-consultation-result');
  const name=form.querySelector('[name=name]'),phone=form.querySelector('[name=phone]'),topic=form.querySelector('[name=topic]');
  if(!name.value.trim()){name.setCustomValidity('نام را وارد کنید.');name.reportValidity();name.setCustomValidity('');return}
  const digits=faToEn(phone.value).replace(/[\s()-]/g,'');
  if(!/^\+?\d{8,15}$/.test(digits)){phone.setCustomValidity('شماره تماس را بررسی کنید.');phone.reportValidity();phone.setCustomValidity('');return}
  if(!topic.value){topic.reportValidity();return}
  result.textContent='اطلاعات فرم بررسی شد؛ این نسخهٔ نمایشی درخواست را به دفتر ارسال نمی‌کند و ذخیره نمی‌کند.';result.hidden=false;result.focus?.();
 }));
 const topic=new URLSearchParams(location.search).get('topic'); if(topic){const select=document.querySelector('#page-consultation-form [name=topic]');if(select&&[...select.options].some(o=>o.value===topic))select.value=topic}
})();
