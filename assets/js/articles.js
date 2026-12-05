(() => {
 const search=document.querySelector('#article-search'),cards=[...document.querySelectorAll('#article-grid [data-category]')],empty=document.querySelector('#article-empty');let category='all';
 const norm=s=>String(s||'').trim().toLocaleLowerCase('fa');
 function filter(){if(!search)return;const q=norm(search.value);let n=0;cards.forEach(card=>{const show=(category==='all'||card.dataset.category===category)&&norm(card.dataset.search+' '+card.textContent).includes(q);card.hidden=!show;if(show)n++});if(empty)empty.hidden=!!n}
 document.querySelectorAll('[data-article-filter]').forEach(btn=>btn.addEventListener('click',()=>{category=btn.dataset.articleFilter;document.querySelectorAll('[data-article-filter]').forEach(b=>b.classList.toggle('active',b===btn));filter()}));search?.addEventListener('input',filter);
 const faqSearch=document.querySelector('#faq-search'),faqItems=[...document.querySelectorAll('#faq-list details')],faqEmpty=document.querySelector('#faq-empty');faqSearch?.addEventListener('input',()=>{const q=norm(faqSearch.value);let n=0;faqItems.forEach(item=>{const show=norm(item.dataset.search+' '+item.textContent).includes(q);item.hidden=!show;if(show)n++});if(faqEmpty)faqEmpty.hidden=!!n});
})();
