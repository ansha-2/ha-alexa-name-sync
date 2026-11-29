// Local presentation state only: changing a page never calls the API.
export const pages=['devices','exceptions','sync','connections','history'];
export function createNavigation(doc,storage){
 const get=id=>doc.getElementById(id);let current='devices';
 try{const saved=storage.getItem('alexa-name-page');if(pages.includes(saved))current=saved}catch{}
 function show(page,{focus=false}={}){
  if(!pages.includes(page))return false;
  current=page;
  for(const name of pages){get('page_'+name).hidden=name!==page;const button=get('nav_'+name);if(name===page)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current')}
  get('page_select').value=page;
  try{storage.setItem('alexa-name-page',page)}catch{}
  if(focus)get('title_'+page).focus({preventScroll:false});
  return true;
 }
 for(const page of pages)get('nav_'+page).onclick=()=>show(page,{focus:true});
 get('page_select').onchange=()=>show(get('page_select').value,{focus:true});
 show(current);
 return{show,current:()=>current};
}
