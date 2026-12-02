export const VERSION='0.2.0';
export const PROJECTS=['SnowRealm 共用','生肖狂飆','52 HUNT','Cardverse','旋界','SnowRealm Commerce','其他專案'];
export const TYPES={character:'角色',costume:'服裝',prop:'道具',environment:'場景',texture:'材質',ui:'UI / 圖示',audio:'音訊',animation:'動畫',other:'其他'};
export const ENGINES=[
{id:'free-auto',name:'免費優先自動路由',tag:'零 API 支出',type:'free',input:'image',license:'生成結果需人工授權審核',desc:'匿名公共 Space 優先，已配置本地引擎備援；不切換付費服務。',url:'https://huggingface.co/docs/hub/spaces-zerogpu'},
{id:'hf-trellis',name:'HF TRELLIS 社群版',tag:'匿名限額',type:'free',input:'image',license:'MIT 模型；輸出及依賴另審',desc:'公開 Gradio API；每日本機最多一次嘗試。',url:'https://huggingface.co/spaces/trellis-community/TRELLIS'},
{id:'tripo',name:'Tripo AI v3 API',tag:'付費鎖定',type:'paid',input:'image',license:'依服務條款',desc:'正式 API 按量付費；預設禁止，需本機設定與逐次同意。',url:'https://developers.tripo3d.ai/en/pricing'},
{id:'trellis2',name:'TRELLIS.2',tag:'本地 GPU',type:'local',input:'image',license:'MIT；依賴另審',desc:'PBR 圖生 3D，Linux / NVIDIA 高顯存。',url:'https://github.com/microsoft/TRELLIS.2'},
{id:'triposr',name:'TripoSR',tag:'本地 GPU',type:'local',input:'image',license:'MIT',desc:'單圖快速重建 GLB，約 6GB VRAM 起。',url:'https://github.com/VAST-AI-Research/TripoSR'},
{id:'trellis1',name:'TRELLIS',tag:'本地 GPU',type:'local',input:'image',license:'MIT；依賴另審',desc:'第一代圖生 3D 備用模型。',url:'https://github.com/microsoft/TRELLIS'},
{id:'hunyuan',name:'Hunyuan3D',tag:'授權限制',type:'restricted',input:'image',license:'社群授權及地域限制',desc:'本地自訂 runner；授權未確認不得送出。',url:'https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1'},
{id:'blender',name:'Blender',tag:'本地加工',type:'local',input:'model',license:'軟體 GPL；資產依來源',desc:'GLB、FBX、OBJ 轉換；靜態模型減面。',url:'https://www.blender.org/'},
{id:'comfyui',name:'ComfyUI',tag:'本地工作流',type:'local',input:'image',license:'依模型與 workflow',desc:'執行已設定的圖片工作流並匯入成果。',url:'https://github.com/Comfy-Org/ComfyUI'},
{id:'fal',name:'fal / Meshy 7.1',tag:'付費備援',type:'paid',input:'image',license:'依服務條款',desc:'多圖、PBR、人形綁骨；逐次確認費用。',url:'https://fal.ai/models/meshy/v7.1/multi-image-to-3d'},
{id:'meshy',name:'Meshy API',tag:'付費備援',type:'paid',input:'image',license:'依方案條款',desc:'多圖重建、GLB、PBR。',url:'https://docs.meshy.ai/en/api/multi-image-to-3d'},
{id:'meshy-rig',name:'Meshy Rigging',tag:'付費備援',type:'paid',input:'model',license:'依方案條款',desc:'支援適合的雙足／四足模型，另匯回跑步動畫。',url:'https://docs.meshy.ai/en/api/rigging'},
{id:'hf',name:'Hugging Face Spaces',tag:'免費額度・手動',type:'manual',license:'依模型',desc:'TRELLIS.2 官方線上 Demo；下載後匯入。',url:'https://huggingface.co/spaces/microsoft/TRELLIS.2'},
{id:'mixamo',name:'Adobe Mixamo',tag:'手動',type:'manual',license:'Adobe 使用條件',desc:'人形骨架與動畫，FBX 匯入後轉換。',url:'https://www.mixamo.com/'},
{id:'rigify',name:'Blender Rigify',tag:'手動',type:'manual',license:'GPL 工具；資產依來源',desc:'特殊骨架、尾巴、耳朵、翅膀、IK。',url:'https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html'},
{id:'imagegen',name:'ChatGPT ImageGen',tag:'手動',type:'manual',license:'依帳戶條款',desc:'設計圖、三視圖、表情、貼圖，從 ChatGPT 匯入。',url:'https://chatgpt.com/'},
{id:'meshy-web',name:'Meshy / Tripo 網頁',tag:'手動',type:'manual',license:'依方案及素材條款',desc:'官方免費額度或付費下載；不擷取網站登入憑證。',url:'https://www.meshy.ai/'}
];
export const ACCEPT=['glb','fbx','obj','blend','png','jpg','jpeg','webp','wav','mp3','ogg','m4a','flac','mp4','webm'];
export const MAX=100*1024*1024;
export const ext=n=>String(n).toLowerCase().split('.').at(-1);
export const cleanId=s=>String(s||'').trim().toUpperCase().replace(/[^A-Z0-9_-]/g,'-').replace(/-+/g,'-').slice(0,64);
export const kind=n=>['glb','fbx','obj','blend'].includes(ext(n))?'model':['png','jpg','jpeg','webp'].includes(ext(n))?'image':['mp4','webm'].includes(ext(n))?'video':'audio';
export function size(n){return n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KB':(n/1048576).toFixed(2)+' MB'}
export function inspectGLB(input){
 const u=input instanceof Uint8Array?input:new Uint8Array(input);const d=new DataView(u.buffer,u.byteOffset,u.byteLength);
 if(u.length<20||d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==u.length)throw Error('無效或截斷的 GLB 2.0');
 let p=12,g=null,bin=0;while(p<u.length){if(p+8>u.length)throw Error('chunk 截斷');let n=d.getUint32(p,true),t=d.getUint32(p+4,true);p+=8;if(n%4||p+n>u.length)throw Error('chunk 長度錯誤');if(t===0x4e4f534a){if(g||p!==20)throw Error('JSON chunk 錯誤');g=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(u.subarray(p,p+n)).trim())}else if(t===0x004e4942)bin=n;p+=n}
 if(!g||g.asset?.version!=='2.0')throw Error('缺少 glTF JSON');
 let errors=[],warnings=[],list=k=>{if(g[k]!==undefined&&!Array.isArray(g[k]))throw Error('無效 '+k);return g[k]||[]};
 for(let b of [...list('buffers'),...list('images')])if(b.uri&&!/^data:/i.test(b.uri))errors.push('含外部資源 URI，須先打包');
 for(let b of list('buffers'))if(!b.uri&&(!Number.isSafeInteger(b.byteLength)||b.byteLength<0||b.byteLength>bin))errors.push('BIN 資料不足');
 for(let v of list('bufferViews')){let b=list('buffers')[v.buffer],o=v.byteOffset??0;if(!b||!Number.isSafeInteger(v.byteLength)||v.byteLength<0||!Number.isSafeInteger(o)||o<0||o+v.byteLength>b.byteLength)errors.push('bufferView 越界')}
 let tri=0,verts=0,prims=0;for(let m of list('meshes'))for(let v of m.primitives||[]){prims++;let a=list('accessors')[v.attributes?.POSITION],i=v.indices===undefined?a:list('accessors')[v.indices];if(!a||!i||!Number.isSafeInteger(a.count)||!Number.isSafeInteger(i.count)||a.count<0||i.count<0){errors.push('無效 POSITION / indices');continue}verts+=a.count;let mode=v.mode??4;if(mode===4)tri+=Math.floor(i.count/3);else if(mode===5||mode===6)tri+=Math.max(0,i.count-2);else warnings.push('含非三角形圖元')}
 if(!prims)errors.push('無可用網格');let bones=new Set();for(let s of list('skins'))for(let j of s.joints||[]){if(!list('nodes')[j])errors.push('無效骨架 joint');bones.add(j)}
 let clips=list('animations').map((x,i)=>String(x.name||'Clip '+(i+1))),extensions=g.extensionsRequired||[];
 if(extensions.some(x=>['KHR_draco_mesh_compression','EXT_meshopt_compression','KHR_texture_basisu'].includes(x)))warnings.push('需額外解碼器，初版預覽可能不支援');
 return {triangles:tri,vertices:verts,meshes:list('meshes').length,primitives:prims,materials:list('materials').length,textures:list('textures').length,skins:list('skins').length,bones:bones.size,animations:clips.length,clips,bytes:u.length,errors:[...new Set(errors)],warnings:[...new Set(warnings)],scope:'結構檢查，非完整 glTF 驗證或蒙皮品質測試'}
}
export function qa(a,r={}){
 let errors=[],warnings=[];if(!a.hash)errors.push('缺少 SHA-256');if(!a.source?.trim())errors.push('來源未填');if(!a.license?.trim()||a.license==='待審核')errors.push('授權未確認');
 for(let [k,s] of [['rights','商用及地區授權'],['visual','美術品質'],['runtime','目標遊戲與裝置'],['owner','負責人批准']])if(!r[k])errors.push(s+'未驗收');
 if(['free-auto','hf-trellis','tripo'].includes(a.engine)&&(!a.providerEvidence?.provider||!a.providerEvidence?.jobId||!a.providerEvidence?.source))errors.push('缺少生成供應商來源證據');
 if(a.engine==='hunyuan'&&!r.territory)errors.push('Hunyuan 地域授權未驗收');
 if(a.kind==='model'){if(ext(a.filename)!=='glb'||!a.metrics)errors.push('正式模型須為自包含 GLB');else{let m=a.metrics;errors.push(...m.errors);let lim=a.type==='character'?30000:a.type==='prop'?20000:100000;if(m.triangles>lim)errors.push('超過 '+lim+' 三角面預算');if(a.type==='character'&&(!m.skins||!m.animations))errors.push('缺少角色骨架或動畫');if(!m.materials)warnings.push('缺少材質');if(m.bytes>15*1048576)warnings.push('超過 15 MB，建議減面及貼圖最佳化');warnings.push(...m.warnings)}}
 return {pass:!errors.length,errors,warnings}
}
export function manifest(assets,release=false){if(release&&assets.some(a=>a.status!=='approved'||!qa(a,a.review).pass))throw Error('正式發布包含未驗收資產');return {schema:'snowrealm.asset-manifest/1',factory:VERSION,createdAt:new Date().toISOString(),release,assets:assets.map(a=>({assetId:a.assetId,version:a.version,project:a.project,type:a.type,kind:a.kind,path:'assets/'+a.assetId+'/v'+a.version+'/'+a.filename,sha256:a.hash,bytes:a.bytes,source:a.source,license:a.license,engine:a.engine,providerEvidence:a.providerEvidence||null,parents:a.parents||[],status:a.status,metrics:a.metrics||null,review:a.review||{},notes:a.notes||''}))}}
export function fixture(){const bin=new Uint8Array(44);new Float32Array(bin.buffer,0,9).set([-.8,0,0,.8,0,0,0,1.2,0]);new Uint16Array(bin.buffer,36,3).set([0,1,2]);let g={asset:{version:'2.0',generator:'SnowRealm QA fixture'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0}],meshes:[{primitives:[{attributes:{POSITION:0},indices:1,material:0}]}],materials:[{doubleSided:true,pbrMetallicRoughness:{baseColorFactor:[.16,.7,.9,1]}}],buffers:[{byteLength:44}],bufferViews:[{buffer:0,byteOffset:0,byteLength:36,target:34962},{buffer:0,byteOffset:36,byteLength:6,target:34963}],accessors:[{bufferView:0,componentType:5126,count:3,type:'VEC3',min:[-.8,0,0],max:[.8,1.2,0]},{bufferView:1,componentType:5123,count:3,type:'SCALAR'}]};let j=new TextEncoder().encode(JSON.stringify(g)),n=Math.ceil(j.length/4)*4,b=new Uint8Array(28+n+bin.length),d=new DataView(b.buffer);d.setUint32(0,0x46546c67,true);d.setUint32(4,2,true);d.setUint32(8,b.length,true);d.setUint32(12,n,true);d.setUint32(16,0x4e4f534a,true);b.fill(32,20,20+n);b.set(j,20);d.setUint32(20+n,bin.length,true);d.setUint32(24+n,0x004e4942,true);b.set(bin,28+n);return b}
