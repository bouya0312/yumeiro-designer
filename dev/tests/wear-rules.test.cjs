const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),{test}=require('node:test');
const source=fs.readFileSync(path.join(__dirname,'../js/game.js'),'utf8');
new vm.Script(source);
const code=source.slice(source.indexOf('function restoreSeparates('),source.indexOf('function read()'));
const {applyWear,normalizeWear,decodeWear}=vm.runInNewContext(code+';({applyWear,normalizeWear,decodeWear})',{fresh:()=>({top:{visible:true,design:0,color:null,pattern:0},bottom:{visible:true,design:0,color:null,pattern:0},dress:{visible:false,design:0,color:null,pattern:0},shoes:{visible:true},hair:{visible:true},wrist:{visible:true}}),variants:{top:[0,1],bottom:[0,1],dress:[0]},colors:['#ed85ba'],patterns:['なし','みずたま']});
const copy=x=>JSON.parse(JSON.stringify(x));
const fresh=()=>copy(decodeWear(null));
test('dress is exclusive and restores all four visibility combinations',()=>{for(const top of [true,false])for(const bottom of [true,false]){const s=fresh();s.top.visible=top;s.bottom.visible=bottom;s.top.design=1;s.bottom.color='#ed85ba';const before=copy(s);applyWear(s,'dress',{visible:true});assert.equal(s.top.visible,false);assert.equal(s.bottom.visible,false);assert.equal(s.shoes.visible,true);applyWear(s,'dress',{visible:true,pattern:1});applyWear(s,'dress',{color:'#ed85ba'});applyWear(s,'dress',{visible:false});assert.deepEqual(s.top,before.top);assert.deepEqual(s.bottom,before.bottom);assert.equal(s.dress.previous,undefined);}});
test('explicit separate selection restores other side and accessories',()=>{for(const k of ['top','bottom']){const s=fresh();s.top.visible=false;s.bottom.visible=false;s.hair.visible=false;applyWear(s,'dress',{visible:true});applyWear(s,k,{visible:true,design:1});assert.equal(s.dress.visible,false);assert.equal(s[k].visible,true);assert.equal(s[k==='top'?'bottom':'top'].visible,false);assert.equal(s.hair.visible,false)}});
test('saved dress retains previous visibility across JSON round trip',()=>{const s=fresh();s.bottom.visible=false;s.top.design=1;applyWear(s,'dress',{visible:true,pattern:1});const restored=decodeWear(copy(s));assert.equal(restored.dress.visible,true);assert.equal(restored.dress.pattern,1);applyWear(restored,'dress',{visible:false});assert.equal(restored.top.visible,true);assert.equal(restored.top.design,1);assert.equal(restored.bottom.visible,false)});
test('old data defaults to no dress and keeps separates',()=>{const s=decodeWear({top:{visible:false,design:1,color:'#ed85ba',pattern:1},bottom:{visible:true,design:1}});assert.equal(s.dress.visible,false);assert.equal(s.top.visible,false);assert.equal(s.top.design,1);assert.equal(s.top.color,'#ed85ba');assert.equal(s.bottom.design,1)});
test('malformed saves normalize safely',()=>{const s=decodeWear({dress:{visible:true,previous:{top:'bad',bottom:false},design:99,pattern:99},top:{visible:true},bottom:{visible:true}});assert.equal(s.top.visible,false);assert.equal(s.bottom.visible,false);assert.equal(s.dress.design,0);assert.equal(s.dress.pattern,0);applyWear(s,'dress',{visible:false});assert.equal(s.top.visible,true);assert.equal(s.bottom.visible,false);assert.equal(decodeWear([]).dress.visible,false)});
test('legacy state with no dress still works',()=>{const s={top:{visible:true},bottom:{visible:true}};applyWear(s,'top',{design:1,visible:true});assert.equal(s.top.design,1);assert.equal(s.bottom.visible,true);assert.equal(normalizeWear(s),s)});

test('dress registration stays hidden without assets and uses one draw slot per category',()=>{
 const register=vm.runInNewContext(source.slice(source.indexOf('function registerDresses('),source.indexOf('let allLayers='))+';registerDresses');
 const order=['base.png','bottom_01_art.png','top_01_art.png','acc.png'],groups={},variants={},names={},positions={},labels={};
 register([],order,groups,variants,names,positions,labels);assert.equal(groups.dress,undefined);
 register([{label:'候補A',art:'dress_01_art.png',origin:[280,451]},{label:'候補B',art:'dress_02_art.png',origin:[280,451]}],order,groups,variants,names,positions,labels);
 assert.equal(order.join(','),'base.png,bottom_01_art.png,top_01_art.png,dress_01_art.png,acc.png');
 assert.equal(variants.dress.length,2);assert.equal(groups.dress.length,1);assert.equal(labels.dress[1],'候補B');assert.equal(positions['dress_01_art.png'][1],451);
});
test('recommended coordinates switch between dresses and separates',()=>{
 const applyCoordinate=vm.runInNewContext(source.slice(source.indexOf('function applyCoordinate('),source.indexOf('for(const [i,d] of dressCatalog.entries())'))+';applyCoordinate',{applyWear});
 const s=fresh();s.hair.visible=false;applyCoordinate(s,{dress:0});assert.equal(s.dress.visible,true);assert.equal(s.top.visible,false);assert.equal(s.bottom.visible,false);
 applyCoordinate(s,{top:1,bottom:1});assert.equal(s.dress.visible,false);assert.equal(s.top.visible,true);assert.equal(s.bottom.visible,true);assert.equal(s.hair.visible,false);
});
