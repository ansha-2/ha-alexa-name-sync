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
  assert.equal(op,'rebind');const body=JSON.parse(options.body);posts.push(body);
  if(stale)return{ok:false,status:409,headers:{get:()=> 'application/json'},json:async()=>({error:'stale_preview'})};
  view.bindings=view.bindings.map(b=>b.registry_id===body.registry_id?{...b,endpoint_id:body.endpoint_id}:b);delete view.automatic_candidates[body.registry_id];view.plans.find(p=>p.registry_id===body.registry_id).action='no_alias';view.revision='r2';
  return{ok:true,json:async()=>({ok:true})};
 }
 return{ok:true,json:async()=>op==='status'?state:op==='labels'?[]:view};
}});
Object.defineProperty(globalThis,'navigator',{configurable:true,value:{language:'en-GB'}});
entities[1].default_name='Other lamp';
view.bindings=entities.map(e=>({registry_id:e.registry_id,endpoint_id:'missing-'+e.registry_id,appliance_id:'old-'+e.registry_id,observed_name:e.default_name,paused:false}));view.automatic_candidates={};
view.plans.forEach(p=>p.reason='missing_or_ambiguous_endpoint');
await import('../alexa_name_sync/app/ui.mjs');const tick=()=>new Promise(resolve=>setImmediate(resolve));await tick();
function editor(name){const item=els.get('auto_exception_list').children.find(el=>el.children[0].textContent===name),box=item.children.find(el=>el.className==='manual-mapping');return{select:box.children[0].children[0],hint:box.children[1],button:box.children[3]}}
let blind=editor('Technical blind'),lamp=editor('Human lamp');assert.equal(blind.select.value,'');assert.equal(lamp.select.value,'amzn1.alexa.endpoint.lamp');assert.match(lamp.hint.textContent,/New device proposed/);assert.equal(posts.length,0);
let pending=lamp.button.onclick();await tick();assert.match(els.get('confirm_message').textContent,/Replace previous binding/);assert.match(els.get('confirm_message').textContent,/same physical device/);els.get('confirm_no').onclick();await pending;assert.equal(posts.length,0);
pending=lamp.button.onclick();await tick();els.get('confirm_yes').onclick();await pending;assert.equal(posts.length,1);assert.equal(view.bindings.length,2);assert.equal(view.bindings.find(b=>b.registry_id==='lamp').endpoint_id,'amzn1.alexa.endpoint.lamp');assert.equal(view.bindings.find(b=>b.registry_id==='blind').endpoint_id,'missing-blind');
blind=editor('Technical blind');blind.select.value='amzn1.alexa.endpoint.blind1';blind.select.onchange();stale=true;pending=blind.button.onclick();await tick();els.get('confirm_yes').onclick();await pending;assert.equal(posts.length,2);assert.equal(view.bindings.find(b=>b.registry_id==='blind').endpoint_id,'missing-blind');assert.match(els.get('message').textContent,/preview changed/);
console.log('Rebind UI PASS: unique proposal selected, duplicates blank, cancel=0 writes, confirmed replacement=1, stale rejected with old binding retained.');
