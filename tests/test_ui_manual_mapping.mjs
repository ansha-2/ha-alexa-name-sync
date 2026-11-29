import assert from 'node:assert/strict';
import fs from 'node:fs';
class El {
 constructor(tag='div',id=''){this.tagName=tag.toUpperCase();this.id=id;this.dataset={};this.value='';this.children=[];this.hidden=false;this.disabled=false;this.textContent=''}
 append(...children){this.children.push(...children)} replaceChildren(...children){this.children=children} setAttribute(k,v){this[k]=v} removeAttribute(k){delete this[k]} focus(){} checkValidity(){return true}
}
const html=fs.readFileSync(new URL('../alexa_name_sync/app/index.html',import.meta.url),'utf8'),els=new Map(),translated=[];
for(const match of html.matchAll(/<([a-z]+)[^>]*\bid="([^"]+)"[^>]*>/g)){const el=new El(match[1],match[2]);const key=match[0].match(/data-i18n="([^"]+)"/);if(key){el.dataset.i18n=key[1];translated.push(el)}els.set(el.id,el)}
for(const[,key]of html.matchAll(/data-i18n="([^"]+)"/g))if(!translated.some(el=>el.dataset.i18n===key)){const el=new El();el.dataset.i18n=key;translated.push(el)}
const entities=[{registry_id:'blind',entity_id:'cover.synthetic',aliases:[null],default_name:'Technical blind',compatible_types:['INTERIOR_BLIND'],enabled:true,in_scope:true},{registry_id:'lamp',entity_id:'light.synthetic',aliases:['Human lamp'],default_name:'Absent name',compatible_types:['LIGHT'],enabled:true,in_scope:true}];
const endpoints=[['blind1','Shade','Technical blind','INTERIOR_BLIND'],['blind2','Shade','Technical blind','INTERIOR_BLIND'],['lamp','Other lamp','Other lamp','LIGHT']].map(([id,name,legacy_name,type])=>({endpoint_id:'amzn1.alexa.endpoint.'+id,appliance_id:'appliance-'+id,name,legacy_name,types:[type]}));
const view={revision:'r1',scope_label:'voice_bridge',entities,endpoints,excluded_entities:[],bindings:[],suggestions:{blind:{status:'ambiguous'}},automatic_candidates:{blind:{status:'no_alias',reason:'no_primary_alias'},lamp:{status:'no_match',reason:'no_matching_alexa'}},plans:entities.map(e=>({registry_id:e.registry_id,action:'blocked',reason:'missing_or_ambiguous_binding'}))};
const state={amazon:true,authenticating:false,ha_connected:true,auto:true,auto_enroll:true,recovery_required:false,history:[],scope_label:'voice_bridge'};let stale=false;const posts=[];
Object.assign(globalThis,{document:{documentElement:{lang:''},visibilityState:'visible',getElementById:id=>els.get(id),createElement:tag=>new El(tag),querySelectorAll:selector=>selector==='[data-i18n]'?translated:[...els.values()].filter(e=>['BUTTON','INPUT','SELECT'].includes(e.tagName)),addEventListener(){}},window:{addEventListener(){}},location:{origin:'https://example.invalid'},localStorage:{getItem:()=>null,setItem(){}},csrf:'synthetic',setInterval:()=>0,fetch:async(url,options)=>{
 const op=url.split('/').at(-1);
 if(options.method==='POST'){
  assert.equal(op,'enroll');const body=JSON.parse(options.body);posts.push(body);
  if(stale)return{ok:false,status:409,headers:{get:()=> 'application/json'},json:async()=>({error:'stale_preview'})};
  view.bindings.push({registry_id:body.registry_id,endpoint_id:body.endpoint_id});delete view.automatic_candidates[body.registry_id];view.plans.find(p=>p.registry_id===body.registry_id).action='no_alias';view.revision='r2';
  return{ok:true,json:async()=>({ok:true})};
 }
 return{ok:true,json:async()=>op==='status'?state:op==='labels'?[]:view};
}});
Object.defineProperty(globalThis,'navigator',{configurable:true,value:{language:'en-GB'}});
await import('../alexa_name_sync/app/ui.mjs');const tick=()=>new Promise(resolve=>setImmediate(resolve));await tick();
function editor(name){const item=els.get('auto_exception_list').children.find(el=>el.children[0].textContent===name),box=item.children.find(el=>el.className==='manual-mapping');return{select:box.children[0].children[0],hint:box.children[1],more:box.children[2],confirm:box.children[3]}}
let blind=editor('Technical blind'),lamp=editor('Human lamp');
assert.equal(blind.select.children.length,3);assert.equal(blind.select.value,'');assert.equal(blind.confirm.disabled,true);assert.ok(blind.select.children.slice(1).every(el=>el.textContent.includes('INTERIOR_BLIND')));
assert.equal(lamp.select.disabled,true);assert.match(lamp.hint.textContent,/No reliable name candidate/);assert.equal(posts.length,0);
blind.select.value='amzn1.alexa.endpoint.blind2';blind.select.onchange();assert.equal(blind.confirm.disabled,false);assert.equal(posts.length,0);
let pending=blind.confirm.onclick();await tick();assert.match(els.get('confirm_message').textContent,/Missing: set the first HA alias/);assert.match(els.get('confirm_message').textContent,/blind2/);els.get('confirm_no').onclick();await pending;assert.equal(posts.length,0);
await els.get('refresh').onclick();blind=editor('Technical blind');assert.equal(blind.select.value,'amzn1.alexa.endpoint.blind2');
pending=blind.confirm.onclick();await tick();els.get('confirm_yes').onclick();await pending;assert.equal(posts.length,1);assert.deepEqual(posts[0],{registry_id:'blind',endpoint_id:'amzn1.alexa.endpoint.blind2',revision:'r1'});
lamp=editor('Human lamp');lamp.more.onclick();assert.equal(lamp.select.children.length,2);assert.equal(lamp.select.disabled,false);assert.match(lamp.hint.textContent,/Extended list/);lamp.select.value='amzn1.alexa.endpoint.lamp';lamp.select.onchange();assert.equal(posts.length,1);
stale=true;pending=lamp.confirm.onclick();await tick();els.get('confirm_yes').onclick();await pending;assert.equal(posts.length,2);assert.match(els.get('message').textContent,/preview changed/);assert.equal(view.bindings.length,1);
console.log('Manual exception mapping PASS: typed ambiguous options, blank selection, missing-name guidance, explicit extended list, no-alias confirmation, refresh persistence, cancel=0 writes, enrollment=1, stale rejection without retry.');
