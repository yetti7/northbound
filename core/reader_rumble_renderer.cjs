/* Single-use server Canvas adapter. No network, scheduler or Discord transport. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const started=performance.now();
async function main(){
 let input='';for await(const chunk of process.stdin){input+=chunk;if(Buffer.byteLength(input)>262144)throw Error('input_limit');}
 const data=JSON.parse(input);
 if(![5,10,15,20,25].includes(data.top)||!Array.isArray(data.rows)||data.rows.length>data.top)throw Error('invalid_data');
 if(!data.rows.length)throw Error('empty_roster');
 for(const row of data.rows)if(typeof row.display_name!=='string'||row.display_name.length>1000||!Number.isFinite(row.value))throw Error('invalid_data');
 const {createCanvas,loadImage,GlobalFonts}=require('@napi-rs/canvas');
 const renderer=require('../static/js/reader_rumble_canvas.js');
 const warnings=[];const assetRoot=fs.realpathSync(process.env.NORTHBOUND_RUMBLE_ASSETS);
 function local(name){const file=fs.realpathSync(path.resolve(assetRoot,name));if(!file.startsWith(assetRoot+path.sep))throw Error('asset_scope');return file;}
 const fontRoot=path.join(process.env.NORTHBOUND_RUMBLE_RUNTIME||'/opt/northbound/reader-rumble','fonts');
 const faces=[['LiberationSans-Regular.ttf','Liberation Sans',400],['LiberationSans-Bold.ttf','Liberation Sans',700],
  ['Gelasio.ttf','Gelasio','400 700'],['NotoSansCJKsc-Regular.otf','Noto Sans CJK SC',400],['NotoColorEmoji.ttf','Noto Color Emoji',400]];
 for(const [file,family,weight] of faces){if(!GlobalFonts.registerFromPath(path.join(fontRoot,file),family,{weight}))throw Error('fonts_unavailable');}
 // Leave the shared/browser declarations unchanged. Resolve approved server fallbacks
 // under their real family names, without altering or renaming the font files.
 const resolveFont=value=>value.replace(/\bArial\b/g,'"Liberation Sans", "Noto Sans CJK SC", "Noto Color Emoji"')
   .replace(/\bGeorgia\b/g,'"Gelasio", "Noto Sans CJK SC", "Noto Color Emoji"');
 async function image(name){
  if(!name)return null;
  try{const file=local(name),bytes=fs.readFileSync(file);if(bytes.length>5242880)throw Error();
   if(bytes.toString('hex',0,8)!=='89504e470d0a1a0a')throw Error();
   const w=bytes.readUInt32BE(16),h=bytes.readUInt32BE(20);if(!w||!h||w>6000||h>6000||w*h>16000000)throw Error();
   const image=await loadImage(bytes);Object.defineProperties(image,{naturalWidth:{value:image.width},naturalHeight:{value:image.height}});return image;
  }catch{warnings.push('artwork_unavailable');return null;}
 }
 const [logo,banner,northbound]=await Promise.all(['logo','banner','northbound'].map(key=>image(data.assets?.[key])));
 const canvas=createCanvas(renderer.W,renderer.H),native=canvas.getContext('2d');
 const ctx=new Proxy(native,{get(target,key){const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;},
  set(target,key,value){return Reflect.set(target,key,key==='font'?resolveFont(value):value,target);}});
 renderer.draw(ctx,data,{logo,banner,northbound,timestamp:data.timestamp});
 const png=await canvas.encode('png');
 if(png.length>8388608)throw Error('output_limit');
 const metrics={elapsed_ms:Math.round((performance.now()-started)*100)/100,max_rss_kib:process.resourceUsage().maxRSS,png_bytes:png.length,width:renderer.W,height:renderer.H,warnings,font_families:GlobalFonts.families};
 process.stderr.write(JSON.stringify(metrics)+'\n');process.stdout.write(png);
}
main().catch(error=>{const known=['input_limit','invalid_data','empty_roster','output_limit','fonts_unavailable'];process.stderr.write(JSON.stringify({error:known.includes(error.message)?error.message:'render_failed',fallback:'formatted_text_message'})+'\n');process.exitCode=2;});
