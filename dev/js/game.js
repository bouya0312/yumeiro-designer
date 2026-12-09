
window.addEventListener("error",e=>{document.getElementById("status").textContent="実行エラー："+e.message});window.addEventListener("unhandledrejection",e=>{document.getElementById("status").textContent="処理エラー："+String(e.reason)});
const batchAssetVersions={"layers/acc_01_left.png":"a3490bddb350","layers/acc_01_left_tintmask.png":"d83a235f782a","layers/acc_01_right.png":"ba89f3a5adb0","layers/acc_01_right_tintmask.png":"d9fbfdeed4f2","layers/b03_front.png":"5ae3b142ea75","layers/b03_front_tintmask.png":"5e3a69a3dbcd","layers/bangs.png":"f98df10386e7","layers/base.png":"484e7b388a23","layers/bottom_01_art.png":"55f95e181040","layers/bottom_01_art_tintmask.png":"9b20a34053c2","layers/bottom_02_art.png":"a1a392bed7d5","layers/bottom_02_art_tintmask.png":"a9a53001106f","layers/bow_left.png":"23c0b338d3ca","layers/bow_right.png":"5eeabdeecbbb","layers/charm_left.png":"cd8b23564b7d","layers/charm_right.png":"2278388ce8e5","layers/d02_front.png":"b3ec53582a61","layers/d02_front_tintmask.png":"2da81fde5b44","layers/dress_01_art.png":"775495a8e6a3","layers/dress_01_art_tintmask.png":"354f1e5c715d","layers/dress_01_rear.png":"44a35326f4ef","layers/lock_left.png":"38214503fb3e","layers/lock_right.png":"69f275bff4c7","layers/shoes_01_left.png":"a21749f25b8b","layers/shoes_01_left_tintmask.png":"ac788165ed69","layers/shoes_01_right.png":"a22c4492d2c9","layers/shoes_01_right_tintmask.png":"8a4187cfe7b3","layers/shoes_02_left.png":"4eb43a0db7ab","layers/shoes_02_left_tintmask.png":"b7cc2b8fd380","layers/shoes_02_right.png":"ff189470f56e","layers/shoes_02_right_tintmask.png":"540dafe64215","layers/t03_front.png":"6cb9b29cb080","layers/t03_front_tintmask.png":"d4323356b597","layers/tail_left.png":"529dd2cbc040","layers/tail_right.png":"2e6ffcb8df44","layers/top_01_art.png":"593f74ca4d69","layers/top_01_art_tintmask.png":"c29965ae70f9","layers/top_02_art.png":"07bccb553855","layers/top_02_art_tintmask.png":"297cea7e9da1","thumbnails/bottom0.png":"33abb650e549","thumbnails/bottom1.png":"7384dd449c3f","thumbnails/bottom2.png":"07d0441cf099","thumbnails/dress0.png":"94043b974d93","thumbnails/dress1.png":"28fbf3df262f","thumbnails/hair0.png":"019ac4d39831","thumbnails/shoes0.png":"0cd5f8bf9664","thumbnails/shoes1.png":"ea3239852f66","thumbnails/top0.png":"ec41187f4b73","thumbnails/top1.png":"6c5d3600e0bb","thumbnails/top2.png":"6487ff76e25f","thumbnails/wrist0.png":"a0a5ffc3f274"};
const colors=['#ed85ba','#b198f2','#69cde8','#78d5a4','#f6c84f','#ff9b65','#dc526a','#f7f7f7','#7184dd'];const patterns=['なし','みずたま','ハート','ほし','しま','チェック'];const key='mira-v120';const clothingCatalog = {
  "schema": 1,
  "slots": [
    {
      "art": "tail_left.png",
      "origin": [
        195,
        78
      ]
    },
    {
      "art": "tail_right.png",
      "origin": [
        715,
        78
      ]
    },
    {
      "category": "dress",
      "role": "rear"
    },
    {
      "art": "base.png",
      "origin": [
        109,
        61
      ]
    },
    {
      "category": "shoes",
      "role": "left"
    },
    {
      "category": "shoes",
      "role": "right"
    },
    {
      "category": "bottom",
      "role": "front"
    },
    {
      "category": "top",
      "role": "front"
    },
    {
      "category": "dress",
      "role": "front"
    },
    {
      "category": "wrist",
      "role": "left"
    },
    {
      "category": "wrist",
      "role": "right"
    },
    {
      "art": "lock_left.png",
      "origin": [
        396,
        311
      ]
    },
    {
      "art": "lock_right.png",
      "origin": [
        711,
        311
      ]
    },
    {
      "art": "bangs.png",
      "origin": [
        383,
        45
      ]
    },
    {
      "category": "hair",
      "role": "front"
    },
    {
      "category": "hair",
      "role": "left"
    },
    {
      "category": "hair",
      "role": "right"
    },
    {
      "category": "hair",
      "role": "leftCharm"
    },
    {
      "category": "hair",
      "role": "rightCharm"
    }
  ],
  "categories": {
    "top": [
      {
        "id": "T01",
        "label": "オリジナル",
        "layers": [
          {
            "role": "front",
            "art": "top_01_art.png",
            "origin": [
              315,
              451
            ],
            "tint": true
          }
        ]
      },
      {
        "id": "T02",
        "label": "セーラー",
        "layers": [
          {
            "role": "front",
            "art": "top_02_art.png",
            "origin": [
              315,
              451
            ],
            "tint": true
          }
        ]
      },
      {
        "id": "T03",
        "label": "リボンパフスリーブブラウス",
        "layers": [
          {
            "role": "front",
            "art": "t03_front.png",
            "origin": [
              315,
              443
            ],
            "tint": true
          }
        ]
      }
    ],
    "bottom": [
      {
        "id": "B01",
        "label": "オリジナル",
        "layers": [
          {
            "role": "front",
            "art": "bottom_01_art.png",
            "origin": [
              160,
              842
            ],
            "tint": true
          }
        ]
      },
      {
        "id": "B02",
        "label": "プリーツ",
        "layers": [
          {
            "role": "front",
            "art": "bottom_02_art.png",
            "origin": [
              280,
              835
            ],
            "tint": true
          }
        ]
      },
      {
        "id": "B03",
        "label": "レースフレアスカート",
        "layers": [
          {
            "role": "front",
            "art": "b03_front.png",
            "origin": [
              280,
              830
            ],
            "tint": true
          }
        ]
      }
    ],
    "shoes": [
      {
        "id": "S01",
        "label": "スターブーツ",
        "layers": [
          {
            "role": "left",
            "art": "shoes_01_left.png",
            "origin": [
              405,
              1811
            ],
            "tint": true
          },
          {
            "role": "right",
            "art": "shoes_01_right.png",
            "origin": [
              613,
              1811
            ],
            "tint": true
          }
        ]
      },
      {
        "id": "S02",
        "label": "スタークロスシューズ",
        "layers": [
          {
            "role": "left",
            "art": "shoes_02_left.png",
            "origin": [
              459,
              2120
            ],
            "tint": true
          },
          {
            "role": "right",
            "art": "shoes_02_right.png",
            "origin": [
              615,
              2120
            ],
            "tint": true
          }
        ]
      }
    ],
    "wrist": [
      {
        "id": "W01",
        "label": "フリルブレスレット",
        "layers": [
          {
            "role": "left",
            "art": "acc_01_left.png",
            "origin": [
              193,
              1023
            ],
            "tint": true
          },
          {
            "role": "right",
            "art": "acc_01_right.png",
            "origin": [
              891,
              1022
            ],
            "tint": true
          }
        ]
      }
    ],
    "hair": [
      {
        "id": "H01",
        "label": "スターリボン",
        "layers": [
          {
            "role": "left",
            "art": "bow_left.png",
            "origin": [
              365,
              46
            ],
            "tint": false
          },
          {
            "role": "right",
            "art": "bow_right.png",
            "origin": [
              715,
              46
            ],
            "tint": false
          },
          {
            "role": "leftCharm",
            "art": "charm_left.png",
            "origin": [
              370,
              199
            ],
            "tint": false
          },
          {
            "role": "rightCharm",
            "art": "charm_right.png",
            "origin": [
              789,
              199
            ],
            "tint": false
          }
        ]
      }
    ],
    "dress": [
      {
        "id": "D01",
        "label": "星降るシフォンワンピース",
        "layers": [
          {
            "role": "front",
            "art": "dress_01_art.png",
            "origin": [
              200,
              474
            ],
            "tint": true
          },
          {
            "role": "rear",
            "art": "dress_01_rear.png",
            "origin": [
              178,
              852
            ],
            "tint": false
          }
        ],
        "shoes": 1
      },
      {
        "id": "D02",
        "label": "クラシカルプリンセスワンピース",
        "layers": [
          {
            "role": "front",
            "art": "d02_front.png",
            "origin": [
              188,
              443
            ],
            "tint": true
          }
        ]
      }
    ]
  }
};
function buildCatalog(config){
 const groups={},variants={},positions={},closetLabels={},tintLayers=new Set(),allLayers=[],order=[],slotMap={},ids=new Set(),files=new Set();
 const names={top:'トップス',bottom:'スカート',shoes:'くつ',wrist:'手首飾り',hair:'髪飾り',dress:'ワンピース'};
 const roles={top:['front'],bottom:['front'],shoes:['left','right'],wrist:['left','right'],hair:['left','right','leftCharm','rightCharm','front'],dress:['front','rear']};
 const prefixes={top:'T',bottom:'B',shoes:'S',wrist:'W',hair:'H',dress:'D'};
 function add(l){
  if(!/^[a-zA-Z0-9_]+\.png$/.test(l.art)||files.has(l.art)||!Array.isArray(l.origin)||l.origin.length!==2||!l.origin.every(x=>Number.isInteger(x)&&x>=0))throw Error('Invalid layer '+l.art);
  files.add(l.art);positions[l.art]=l.origin;allLayers.push(l.art);if(l.tint)tintLayers.add(l.art);
 }
 for(const [k,items] of Object.entries(config.categories)){
  if(!roles[k]||!Array.isArray(items)||!items.length)throw Error('Invalid category '+k);
  groups[k]=[];variants[k]=[];closetLabels[k]=[];
  for(const item of items){
   if(!new RegExp('^'+prefixes[k]+'[0-9]{2,}$').test(item.id)||ids.has(item.id)||!item.label||!item.layers?.length)throw Error('Invalid clothing ID '+item.id);
   ids.add(item.id);closetLabels[k].push(item.label);variants[k].push(item.layers[0].art);
   const used=new Set();
   for(const l of item.layers){if(!roles[k].includes(l.role)||used.has(l.role))throw Error('Invalid role '+l.role);used.add(l.role);add(l)}
   const required=k==='shoes'||k==='wrist'?['left','right']:k==='hair'?[]:['front'];
   if(!required.every(r=>used.has(r))||k==='hair'&&!used.has('front')&&!(used.has('left')&&used.has('right')))throw Error('Missing required layer '+item.id);
  }
 }
 for(const slot of config.slots){
  if(slot.art){add(slot);order.push(slot.art);continue}
  const k=slot.category;
  if(!groups[k]||!roles[k].includes(slot.role))throw Error('Invalid draw slot');
  const token=k+':'+slot.role;
  if(slotMap[token])throw Error('Duplicate draw slot '+token);
  slotMap[token]=slot;order.push(token);groups[k].push(token);
 }
 for(const [k,items] of Object.entries(config.categories))for(const item of items)for(const l of item.layers)if(!slotMap[k+':'+l.role])throw Error('Missing draw slot '+l.role);
 return {groups,variants,positions,closetLabels,tintLayers,allLayers,order,slotMap,names};
}
function resolveDrawLayer(slot,slotMap,catalog,state){
 const spec=slotMap[slot];
 if(!spec)return {name:slot,wear:null};
 const wear=state[spec.category];
 if(!wear?.visible)return null;
 const item=catalog.categories[spec.category][wear.design];
 const layer=item?.layers.find(l=>l.role===spec.role);
 return layer?{name:layer.art,wear}:null;
}
const {groups,variants,positions,closetLabels,tintLayers,allLayers,order,slotMap,names}=buildCatalog(clothingCatalog);
const dressCatalog=clothingCatalog.categories.dress;
const canvas=document.querySelector('#art'),ctx=canvas.getContext('2d');let active='top',state=fresh(),assets={},bg='白';function fresh(){return Object.fromEntries(Object.keys(groups).map(k=>[k,{visible:k!=='dress',color:null,pattern:0,design:0}]))}function restoreSeparates(s){const d=s.dress;if(!d)return;for(const k of ['top','bottom'])if(s[k])s[k].visible=typeof d.previous?.[k]==='boolean'?d.previous[k]:true;delete d.previous}
function applyWear(s,k,patch){if(!s[k])return s;const d=s.dress;if(k==='dress'){if(patch.visible===true&&!d.visible){d.previous={top:s.top?.visible===true,bottom:s.bottom?.visible===true}}else if(patch.visible===false&&d.visible){restoreSeparates(s)}Object.assign(d,patch);if(d.visible){if(s.top)s.top.visible=false;if(s.bottom)s.bottom.visible=false}return s}if((k==='top'||k==='bottom')&&patch.visible===true&&d?.visible){restoreSeparates(s);d.visible=false}Object.assign(s[k],patch);return s}
function normalizeWear(s){const d=s.dress;if(d?.visible){d.previous={top:typeof d.previous?.top==='boolean'?d.previous.top:true,bottom:typeof d.previous?.bottom==='boolean'?d.previous.bottom:true};if(s.top)s.top.visible=false;if(s.bottom)s.bottom.visible=false}else if(d)delete d.previous;return s}
function decodeWear(obj){const s=fresh();if(!obj||typeof obj!=='object'||Array.isArray(obj))return s;for(const k of Object.keys(s)){const a=obj[k];if(!a||typeof a!=='object'||Array.isArray(a))continue;s[k]={visible:k==='dress'?a.visible===true:a.visible!==false,design:Number.isInteger(a.design)&&a.design>=0&&a.design<(variants[k]?.length||1)?a.design:0,color:colors.includes(a.color)?a.color:null,pattern:Number.isInteger(a.pattern)&&a.pattern>=0&&a.pattern<patterns.length?a.pattern:0};if(k==='dress'&&a.previous&&typeof a.previous==='object')s[k].previous={top:a.previous.top,bottom:a.previous.bottom}}return normalizeWear(s)}
function read(){let raw=localStorage.getItem(key);if(!raw)return null;return decodeWear(JSON.parse(raw))}function url(n){return 'assets/layers/'+n+'?v='+(batchAssetVersions["layers/"+n] ?? ((n.startsWith('dress_01_')||n.startsWith('shoes_02_'))?'0.15.0-d01.5':'0.14.1'))}function load(src){return new Promise((res,rej)=>{const im=new Image();const timer=setTimeout(()=>rej(Error("画像の読み込みがタイムアウトしました")),15000);im.onload=()=>{clearTimeout(timer);res(im)};im.onerror=()=>{clearTimeout(timer);rej(Error("画像を開けません"))};im.src=src})}function scratch(w,h){let c=document.createElement('canvas');c.width=w;c.height=h;return c.getContext('2d',{willReadFrequently:true})}function pat(p,x,y){let a=x%54-27,b=y%54-27;if(p===1)return a*a+b*b<45;if(p===2)return (a+6)**2+(b+4)**2<38||(a-6)**2+(b+4)**2<38||b>=-3&&b<12&&Math.abs(a)<12-b;if(p===3)return Math.abs(a)+Math.abs(b)<12||Math.abs(a)<2&&Math.abs(b)<16||Math.abs(b)<2&&Math.abs(a)<16;if(p===4)return x%34<9;if(p===5)return (Math.floor(x/24)+Math.floor(y/24))%2===0;return false}function renderLayer(n,s){let a=assets[n];if(!a.mask||!s||(!s.color&&!s.pattern))return a.im;const sig=s.color+'|'+s.pattern;if(a.sig===sig)return a.render;let t=scratch(a.w,a.h),d=t.createImageData(a.w,a.h);d.data.set(a.pixels);let c=s.color?[1,3,5].map(i=>parseInt(s.color.slice(i,i+2),16)):null;for(let i=0;i<d.data.length;i+=4){let f=a.mask[i/4]/255;if(!f||!d.data[i+3])continue;let r=d.data[i],g=d.data[i+1],b=d.data[i+2],l=(r*.299+g*.587+b*.114)/255;let hit=s.pattern&&pat(s.pattern,i/4%a.w+a.x,Math.floor(i/4/a.w)+a.y);for(let j=0;j<3;j++){let v=c?Math.min(255,c[j]*(.45+l*.85)):d.data[i+j];if(hit)v=v*.6+255*.4;d.data[i+j]=d.data[i+j]*(1-f)+v*f}}t.putImageData(d,0,0);a.sig=sig;a.render=t.canvas;return a.render}function draw(){
    ctx.clearRect(0,0,1200,2400);
    for(const slot of order){
        const resolved=resolveDrawLayer(slot,slotMap,clothingCatalog,state);
        if(!resolved)continue;
        const {name,wear}=resolved,layer=assets[name];
        ctx.drawImage(renderLayer(name,wear),layer.x,layer.y);
    }
    canvas.hidden=false;
    document.querySelector('#preview').hidden=true;
}
function button(id,label,fn,selected=false){let b=document.createElement('button');b.textContent=label;b.setAttribute('aria-pressed',String(selected));b.onclick=fn;document.querySelector('#'+id).append(b);return b}function thumbUrl(k){return 'assets/thumbnails/'+k+'.png?v='+(batchAssetVersions["thumbnails/"+k+".png"] ?? ((k==='dress0'||k==='shoes1')?'0.15.0-d01.5':'0.15.0'))}state=fresh();
function closet(){let s=state[active];closetLabels[active].forEach((label,i)=>{let b=button('designs',label,()=>change({design:i,visible:true}),s.visible&&(s.design||0)===i);b.className='outfit';let im=document.createElement('img');im.src=thumbUrl(active+i);im.alt='';b.prepend(im)});let b=button('designs','はずす',()=>change({visible:false}),!s.visible);b.className='outfit';let x=document.createElement('span');x.className='empty';x.textContent='×';b.prepend(x)}function update(){for(const id of ['parts','visibility','colors','patterns','designs'])document.querySelector('#'+id).replaceChildren();for(const k of Object.keys(groups))button('parts',names[k],()=>{active=k;update()},active===k);for(const k of Object.keys(groups))button('visibility',names[k]+(state[k].visible?' ✓':' ×'),()=>{applyWear(state,k,{visible:!state[k].visible});draw();update()},state[k].visible);closet();let disabled=active==='hair';let b=button('colors','もとの色',()=>change({color:null}),!state[active].color);b.disabled=disabled;for(const c of colors){let b=button('colors',state[active].color===c?'✓':'',()=>change({color:c}),state[active].color===c);b.className='sw';b.style.background=c;b.setAttribute('aria-label','色 '+c);b.disabled=disabled}patterns.forEach((p,i)=>{let b=button('patterns',p,()=>change({pattern:i}),state[active].pattern===i);b.disabled=disabled});document.querySelector('#note').textContent=disabled?'髪飾りは着脱のみ':'着色マスクの範囲だけ色・柄が変わります。'}function change(v){applyWear(state,active,v);draw();update()}function msg(t){document.querySelector('#message').textContent=t}async function init(){let done=0;const status=document.getElementById('status');status.textContent='画像準備中 0/'+allLayers.length;for(const n of allLayers){try{let im=await load(url(n));let [x,y]=positions[n];let a={im,x,y,w:im.width,h:im.height};if(tintLayers.has(n)){let mask=await load(url(n.replace('.png','_tintmask.png')));if(mask.width!==a.w||mask.height!==a.h)throw Error('着色マスクの寸法が一致しません');let t=scratch(a.w,a.h);t.drawImage(im,0,0);a.pixels=t.getImageData(0,0,a.w,a.h).data;t.clearRect(0,0,a.w,a.h);t.drawImage(mask,0,0);let md=t.getImageData(0,0,a.w,a.h).data;a.mask=new Uint8Array(a.w*a.h);for(let i=0;i<a.mask.length;i++)a.mask[i]=md[i*4];t.canvas.width=1;t.canvas.height=1}assets[n]=a;status.textContent='画像準備中 '+(++done)+'/'+allLayers.length;await new Promise(r=>setTimeout(r,0))}catch(e){throw Error(n+'：'+e.message)}}try{state=read()||fresh()}catch(e){}draw();update();document.querySelector('#gate').disabled=false;document.querySelector('#status').textContent='✓ Ver.0.17.0 操作できます'}document.querySelector('#save').onclick=()=>{try{localStorage.setItem(key,JSON.stringify(state));msg('きろくしたよ！')}catch(e){msg('この環境では保存できません')}};document.querySelector('#restore').onclick=()=>{try{let s=read();if(!s){msg('まだきろくがないよ');return}state=s;draw();update();msg('よみこんだよ！')}catch(e){msg('読み込みできません')}};document.querySelector('#reset').onclick=()=>{state=fresh();draw();update();msg('もとにもどしたよ')};const exportDialog=document.querySelector('#exportDialog'),exportImage=document.querySelector('#exportImage'),exportStatus=document.querySelector('#exportStatus'),exportShare=document.querySelector('#exportShare'),exportDownload=document.querySelector('#exportDownload');let exportURL=null,exportFile=null,exportGeneration=0;function clearExport(){exportGeneration++;exportImage.removeAttribute('src');exportImage.hidden=true;exportDownload.removeAttribute('href');exportDownload.hidden=true;exportShare.hidden=true;exportShare.disabled=false;exportFile=null;if(exportURL){URL.revokeObjectURL(exportURL);exportURL=null}}exportDialog.addEventListener('close',clearExport);document.querySelector('#exportClose').onclick=()=>exportDialog.close();document.querySelector('#export').onclick=()=>{clearExport();const generation=exportGeneration;exportStatus.textContent='画像を準備しています…';exportDialog.showModal();try{canvas.toBlob(blob=>{if(generation!==exportGeneration||!exportDialog.open)return;if(!blob||!blob.size){exportStatus.textContent='画像を作成できませんでした。閉じてもう一度お試しください。';return}try{exportURL=URL.createObjectURL(blob);exportDownload.href=exportURL;exportDownload.hidden=false;exportImage.onload=()=>{if(generation===exportGeneration){exportImage.hidden=false;exportStatus.textContent='画像を長押しするか、下のボタンから保存してください。'}};exportImage.onerror=()=>{if(generation===exportGeneration)exportStatus.textContent='画像のプレビューを表示できません。PNGダウンロードをお試しください。'};exportImage.src=exportURL;try{exportFile=new File([blob],'mira-coordinate.png',{type:'image/png'});exportShare.hidden=!(navigator.share&&navigator.canShare&&navigator.canShare({files:[exportFile]}))}catch(e){exportShare.hidden=true}}catch(e){exportStatus.textContent='画像の準備に失敗しました。もう一度お試しください。'}},'image/png')}catch(e){exportStatus.textContent='画像を作成できませんでした。'}};exportShare.onclick=async()=>{if(!exportFile)return;exportShare.disabled=true;try{await navigator.share({files:[exportFile]});if(exportDialog.open)exportStatus.textContent='共有メニューの操作が終了しました。写真やファイルをご確認ください。'}catch(e){if(e.name!=='AbortError'&&exportDialog.open)exportStatus.textContent='共有できませんでした。画像の長押し保存かPNGダウンロードをお試しください。'}finally{exportShare.disabled=false}};for(const [label,color] of [['白','#fff'],['暗色','#382c45'],['水色','#c9e9f4']])button('backgrounds',label,()=>{document.querySelector('#stage').style.background=color;for(const b of document.querySelector('#backgrounds').children)b.setAttribute('aria-pressed',String(b.textContent===label))},label==='白');
// Coordinated outfits reuse approved artwork; accessories and saved data remain unchanged.
const coordinateSets=[{label:'オリジナルコーデ',top:0,bottom:0},{label:'セーラーコーデ',top:1,bottom:1},{label:'ミックスコーデ A',top:0,bottom:1},{label:'ミックスコーデ B',top:1,bottom:0}];function applyCoordinate(s,p){if(Number.isInteger(p.dress)&&s.dress){applyWear(s,'dress',{design:p.dress,visible:true,color:null,pattern:0});if(Number.isInteger(p.shoes))applyWear(s,'shoes',{design:p.shoes,visible:true,color:null,pattern:0})}else{applyWear(s,'top',{design:p.top,visible:true,color:null,pattern:0});applyWear(s,'bottom',{design:p.bottom,visible:true,color:null,pattern:0})}return s}
const manifestCoordinates=clothingCatalog.coordinates || [];
for(const [i,d] of dressCatalog.entries()){
    const id=clothingCatalog.categories.dress[i].id;
    if(!manifestCoordinates.some(preset=>preset.items.dress===id)){
        coordinateSets.push({label:d.label+'コーデ',dress:i,shoes:d.shoes});
    }
}
const batchTop=clothingCatalog.categories.top.findIndex(item=>item.id==='T03');
const batchBottom=clothingCatalog.categories.bottom.findIndex(item=>item.id==='B03');
if(batchTop>=0&&batchBottom>=0)coordinateSets.push({label:'リボン＆レースコーデ',top:batchTop,bottom:batchBottom});
for(const preset of manifestCoordinates){
    const selection=Object.fromEntries(Object.entries(preset.items).map(([category,id])=>
        [category,clothingCatalog.categories[category].findIndex(item=>item.id===id)]));
    coordinateSets.push({label:preset.label,...selection});
}
for(const p of coordinateSets)button('coordinateSets',p.label,()=>{applyCoordinate(state,p);draw();update();msg(p.label+'にしたよ！')});
init().catch(e=>{document.querySelector('#status').textContent='読み込み失敗：'+e.message+'。Safariでページを開き直してください。'});