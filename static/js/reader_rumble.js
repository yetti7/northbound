/* One fixed-size Canvas PNG supplies preview, enlargement and download. */
(() => {
  const node=document.getElementById('reader-rumble-data'),form=document.querySelector('[data-rumble-controls]');
  if(!node){form?.addEventListener('change',()=>form.requestSubmit());return;}
  const data=JSON.parse(node.textContent), target=document.querySelector('[data-rumble-image]'),
    button=document.querySelector('[data-rumble-download]'), status=document.querySelector('[data-rumble-status]');
  if(!data.rows.length){button.disabled=true;target.replaceChildren();status.textContent='No Readers match these settings.';form.addEventListener('change',()=>form.requestSubmit());return;}
  const W=1080,H=1350,PAD=56,GOLD='#e8cc90',INK='#f7f0df',MUTED='#b8b5c8';
  let url='',filename='',version=0,invalidated=false,opener=null;
  const dialog=document.createElement('dialog');dialog.className='rumble-image-dialog';dialog.setAttribute('aria-label','Enlarged Reader Rumble');
  const close=document.createElement('button');close.type='button';close.className='button secondary';close.textContent='Close preview';
  const viewport=document.createElement('div');viewport.className='rumble-image-viewport';viewport.tabIndex=0;viewport.setAttribute('aria-label','Full-resolution Reader Rumble');
  const large=document.createElement('img');large.alt='Full-resolution Reader Rumble';viewport.append(large);dialog.append(close,viewport);document.body.append(dialog);
  close.addEventListener('click',()=>dialog.close());dialog.addEventListener('click',event=>{if(event.target===dialog)dialog.close();});
  dialog.addEventListener('close',()=>opener?.focus());
  function clearPreview(){
    ++version;invalidated=true;button.disabled=true;target.replaceChildren();large.removeAttribute('src');
    if(dialog.open)dialog.close();if(url){URL.revokeObjectURL(url);url='';}
    status.textContent='Updating preview…';
  }
  // A new request obtains a newly authorized roster/ranking, including larger Top N.
  form.addEventListener('change',()=>{clearPreview();form.requestSubmit();});
  function loadImage(value){
    if(!value)return Promise.resolve(null);
    let parsed;try{parsed=new URL(value,location.href);}catch{return Promise.resolve(null);}
    if(!['http:','https:'].includes(parsed.protocol))return Promise.resolve(null);
    return new Promise(resolve=>{const image=new Image();image.crossOrigin='anonymous';image.referrerPolicy='no-referrer';
      const timer=setTimeout(()=>{image.src='';resolve(null);},5000);
      image.onload=()=>{clearTimeout(timer);resolve(image.naturalWidth&&image.naturalHeight?image:null);};
      image.onerror=()=>{clearTimeout(timer);resolve(null);};image.src=parsed.href;});
  }
  async function render(){
    const current=version;
    const [logo,banner,northbound]=await Promise.all([loadImage(data.logo),loadImage(data.banner),loadImage('/static/branding/northbound-header-dark.png')]);
    if(current!==version)return;
    const now=new Date(),parts=new Intl.DateTimeFormat('en-US',{timeZone:data.timezone,year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
    const part=kind=>parts.find(p=>p.type===kind).value;
    filename=data.filename+'-'+part('year')+'-'+part('month')+'-'+part('day')+'.png';
    const timestamp=new Intl.DateTimeFormat('en-US',{timeZone:data.timezone,dateStyle:'medium',timeStyle:'long'}).format(now);
    const canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;
    const ctx=canvas.getContext('2d');if(!ctx)throw Error('Canvas unavailable');
    try{
      ReaderRumbleCanvas.draw(ctx,data,{logo,banner,northbound,timestamp});
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));if(!blob)throw Error('PNG unavailable');
      if(current!==version)return;
      url=URL.createObjectURL(blob);const preview=document.createElement('img');preview.src=url;preview.alt=`Reader Rumble · ${data.team} · ${data.metric} · ${data.rows.length} Readers`;preview.width=W;preview.height=H;
      const enlarge=document.createElement('button');enlarge.type='button';enlarge.className='rumble-png-button';enlarge.setAttribute('aria-label','Enlarge Reader Rumble');enlarge.setAttribute('aria-haspopup','dialog');enlarge.append(preview);target.replaceChildren(enlarge);large.src=url;
      enlarge.addEventListener('click',()=>{opener=enlarge;dialog.showModal();close.focus();});
      status.textContent='PNG ready. Select the image to enlarge it. Generated '+timestamp+' ('+data.timezone+').';button.disabled=false;
    }finally{canvas.width=canvas.height=0;}
  }
  button.addEventListener('click',()=>{if(!url||invalidated)return;const a=document.createElement('a');a.href=url;a.download=filename;a.click();});
  window.addEventListener('pagehide',event=>{if(url&&!event.persisted)URL.revokeObjectURL(url);});
  window.addEventListener('pageshow',event=>{if(event.persisted&&invalidated)form.requestSubmit();});
  render().catch(()=>{if(!invalidated)status.textContent='Could not create this PNG. The accessible leaderboard remains available.';});
})();
