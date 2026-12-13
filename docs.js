(()=>{
 const search=document.querySelector('[data-doc-search]'),sections=[...document.querySelectorAll('.docs-article section')],empty=document.querySelector('.docs-search-empty');
 if(search){
  search.addEventListener('input',()=>{const query=search.value.trim().toLocaleLowerCase();let matches=0;for(const section of sections){const found=!query||section.textContent.toLocaleLowerCase().includes(query);section.hidden=!found;if(found)matches++;}empty?.classList.toggle('visible',matches===0);});
  document.addEventListener('keydown',event=>{const editing=/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName||'');if(event.key==='/'&&!editing){event.preventDefault();search.focus();}if(event.key==='Escape'&&document.activeElement===search){search.value='';search.dispatchEvent(new Event('input'));search.blur();}});
 }
 document.querySelectorAll('[data-copy]').forEach(button=>button.addEventListener('click',async()=>{const text=document.getElementById(button.dataset.copy)?.textContent||'';try{await navigator.clipboard.writeText(text);button.textContent='已复制';setTimeout(()=>button.textContent='复制',1800);}catch{button.textContent='请选中下方命令复制';}}));
 const links=[...document.querySelectorAll('.docs-toc a')];if('IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting)links.forEach(link=>link.classList.toggle('active',link.hash==='#'+entry.target.id))},{rootMargin:'-90px 0px -65% 0px'});sections.forEach(section=>observer.observe(section));}
})();
