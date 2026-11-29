import assert from 'node:assert/strict';
import {createNavigation,pages} from '../alexa_name_sync/app/navigation.mjs';
const els=new Map();
for(const page of pages)for(const prefix of ['page_','nav_','title_'])els.set(prefix+page,{hidden:false,attributes:{},setAttribute(k,v){this.attributes[k]=v},removeAttribute(k){delete this.attributes[k]},focus(){this.focused=true}});
els.set('page_select',{value:''});
const values=new Map();const doc={getElementById:id=>els.get(id)};
const storage={getItem:key=>values.get(key),setItem:(key,value)=>values.set(key,value)};
const nav=createNavigation(doc,storage);
function selected(page){assert.equal(nav.current(),page);assert.equal(els.get('page_select').value,page);for(const name of pages){assert.equal(els.get('page_'+name).hidden,name!==page);assert.equal(els.get('nav_'+name).attributes['aria-current'],name===page?'page':undefined)}}
selected('devices');
els.get('nav_exceptions').onclick();selected('exceptions');assert.equal(els.get('title_exceptions').focused,true);
els.get('page_select').value='history';els.get('page_select').onchange();selected('history');
assert.equal(values.get('alexa-name-page'),'history');assert.equal(nav.show('bogus'),false);selected('history');
assert.equal(createNavigation(doc,storage).current(),'history');
values.set('alexa-name-page','bogus');assert.equal(createNavigation(doc,storage).current(),'devices');
assert.equal(createNavigation(doc,{getItem(){throw Error('unavailable')},setItem(){throw Error('unavailable')}}).current(),'devices');
assert.equal(createNavigation(doc,undefined).show('connections'),true);
console.log('Navigation PASS: one visible page, active marker, desktop/mobile controls, focus, persistence, invalid/blocked storage fallback; no network dependency.');
