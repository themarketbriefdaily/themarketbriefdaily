/** Canvas LED matrix: neutral unlit pixels, sampled glyphs and restrained light bloom. */
export function paintLedRibbon(canvas,segments,maxWidth,{fontSize=288}={}){
 const font=`600 ${fontSize}px "Courier New", monospace`,pitch=8;
 const c=canvas.getContext('2d');c.font=font;
 const parts=segments.flatMap(item=>[{...item},{text:'  ·  ',color:'#707674'}]);
 const widths=parts.map(item=>c.measureText(item.text).width),total=widths.reduce((a,b)=>a+b,0)+288;
 canvas.width=Math.min(Math.ceil(total),maxWidth);canvas.height=1024;
 const w=canvas.width,h=canvas.height,scale=Math.min(1,w/total);
 const background=c.createLinearGradient(0,0,0,h);background.addColorStop(0,'#171919');background.addColorStop(.2,'#090b0b');background.addColorStop(1,'#111313');
 c.fillStyle=background;c.fillRect(0,0,w,h);
 // The unlit matrix remains visible between glyphs, like a physical trading-floor display.
 const tile=document.createElement('canvas');tile.width=tile.height=pitch;
 const t=tile.getContext('2d');t.fillStyle='#292d2c';t.beginPath();t.arc(4,4,1.6,0,Math.PI*2);t.fill();
 c.fillStyle=c.createPattern(tile,'repeat');c.fillRect(0,0,w,h);
 c.strokeStyle='#5e666333';c.lineWidth=1;
 for(let x=0;x<w;x+=768)c.strokeRect(x+.5,.5,768,h-1);
 const mask=document.createElement('canvas');mask.width=w;mask.height=h;
 const m=mask.getContext('2d',{willReadFrequently:true});m.font=font;m.textBaseline='middle';m.fillStyle='#fff';m.scale(scale,1);
 let x=144;const ranges=parts.map((item,i)=>{const start=x;m.fillText(item.text,x,520);x+=widths[i];return {start:start*scale,end:x*scale,color:item.color};});
 const pixels=m.getImageData(0,0,w,h).data;
 let litPixels=0;
 for(const range of ranges){
  c.beginPath();let count=0;
  for(let y=4;y<h;y+=pitch)for(let x=Math.max(4,Math.ceil((range.start-4)/pitch)*pitch+4);x<Math.min(w,range.end);x+=pitch){
   if(pixels[(y*w+x)*4+3]<105)continue;
   c.moveTo(x+2.6,y);c.arc(x,y,2.6,0,Math.PI*2);count++;
  }
  litPixels+=count;if(!count)continue;
  c.fillStyle=range.color;c.shadowColor=range.color;c.shadowBlur=14;c.fill();c.shadowBlur=0;c.fill();
 }
 c.fillStyle='#00000010';for(let y=2;y<h;y+=6)c.fillRect(0,y,w,1);
 return {width:w,height:h,pitch,scale,litPixels};
}
