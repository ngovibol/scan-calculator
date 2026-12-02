/* Small digit reader: a 3-layer CNN trained on Khmer + Latin digits (printed fonts and hand-written),
   28x28 glyph -> 11 classes (0-9, 10 = not a digit). Runs in plain JS, a few ms per glyph. */
(function(){
  let W=null,loading=null;
  function dec(o){const b=atob(o.data),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new Float32Array(u.buffer);}
  function load(url){
    if(!loading)loading=fetch(url).then(r=>{if(!r.ok)throw new Error('digits '+r.status);return r.json();}).then(j=>{W={};for(const k in j)W[k]={s:j[k].shape,d:dec(j[k])};return W;}).catch(e=>{loading=null;throw e;});
    return loading;
  }
  /* 3x3 'same' conv + bias + relu, then 2x2 max pool (floor) */
  function convPool(x,C,H,Wd,w,b,O){
    const y=new Float32Array(O*H*Wd);
    for(let o=0;o<O;o++){const bo=b[o];
      for(let yy=0;yy<H;yy++)for(let xx=0;xx<Wd;xx++){let s=bo;
        for(let c=0;c<C;c++){const wb=(o*C+c)*9,xb=c*H*Wd;
          for(let ky=-1;ky<=1;ky++){const iy=yy+ky;if(iy<0||iy>=H)continue;const r=xb+iy*Wd,wr=wb+(ky+1)*3;
            for(let kx=-1;kx<=1;kx++){const ix=xx+kx;if(ix<0||ix>=Wd)continue;s+=x[r+ix]*w[wr+kx+1];}}}
        y[(o*H+yy)*Wd+xx]=s>0?s:0;}}
    const H2=H>>1,W2=Wd>>1,z=new Float32Array(O*H2*W2);
    for(let o=0;o<O;o++)for(let yy=0;yy<H2;yy++)for(let xx=0;xx<W2;xx++){const i=(o*H+yy*2)*Wd+xx*2;
      z[(o*H2+yy)*W2+xx]=Math.max(y[i],y[i+1],y[i+Wd],y[i+Wd+1]);}
    return z;
  }
  function classify(g){ /* g: Float32Array(784), ink 0..1 */
    let x=convPool(g,1,28,28,W.c0.d,W.b0.d,16);
    x=convPool(x,16,14,14,W.c1.d,W.b1.d,32);
    x=convPool(x,32,7,7,W.c2.d,W.b2.d,64);
    const h=new Float32Array(64),f0=W.f0.d,g0=W.g0.d;
    for(let j=0;j<64;j++){let s=g0[j];for(let i=0;i<576;i++)s+=x[i]*f0[i*64+j];h[j]=s>0?s:0;}
    const lg=new Float32Array(11),f1=W.f1.d,g1=W.g1.d;let m=-1e9;
    for(let k=0;k<11;k++){let s=g1[k];for(let j=0;j<64;j++)s+=h[j]*f1[j*11+k];lg[k]=s;if(s>m)m=s;}
    let t=0;for(let k=0;k<11;k++){lg[k]=Math.exp(lg[k]-m);t+=lg[k];}
    let best=0;for(let k=0;k<11;k++){lg[k]/=t;if(lg[k]>lg[best])best=k;}
    return {d:best,p:lg[best],probs:lg};
  }
  /* gray: Float32Array of a crop (w x h, 0..255). Same steps as training: ink = bg - gray, scale to 0..1,
     tight box at 35% ink, longest side 20 px, centred in 28x28. */
  function glyph(gray,w,h){
    const s=Array.from(gray).sort((a,b)=>a-b),bg=s[Math.floor(s.length*.95)];
    const ink=new Float32Array(w*h);let m=0;for(let i=0;i<w*h;i++){const v=bg-gray[i];ink[i]=v>0?v:0;if(ink[i]>m)m=ink[i];}
    if(m<12)return null;
    let x0=w,x1=-1,y0=h,y1=-1;for(let y=0;y<h;y++)for(let x=0;x<w;x++){const v=(ink[y*w+x]/=m);if(v>.35){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y;}}
    if(x1<0)return null;
    const bw=x1-x0+1,bh=y1-y0+1,k=20/Math.max(bw,bh),nw=Math.max(1,Math.round(bw*k)),nh=Math.max(1,Math.round(bh*k));
    const out=new Float32Array(784),ox=(28-nw)>>1,oy=(28-nh)>>1;
    /* area-average resample (downscale) / bilinear-ish for upscale */
    for(let yy=0;yy<nh;yy++)for(let xx=0;xx<nw;xx++){
      const sx0=x0+xx/k,sx1=x0+(xx+1)/k,sy0=y0+yy/k,sy1=y0+(yy+1)/k;let s=0,a=0;
      for(let y=Math.floor(sy0);y<Math.ceil(sy1);y++)for(let x=Math.floor(sx0);x<Math.ceil(sx1);x++){
        if(x<0||y<0||x>=w||y>=h)continue;const wy=Math.min(y+1,sy1)-Math.max(y,sy0),wx=Math.min(x+1,sx1)-Math.max(x,sx0);const ww=wx*wy;if(ww<=0)continue;s+=ink[y*w+x]*ww;a+=ww;}
      out[(oy+yy)*28+ox+xx]=a?s/a:0;}
    return out;
  }
  window.DigitNet={load,classify,glyph,ready:()=>!!W};
})();
