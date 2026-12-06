/* Solar timing and homepage integration checks. Read-only; no providers or trading state. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
async function main(){
 const source=fs.readFileSync(path.join(root,'assets/exchange-home/london-light.js'),'utf8');
 const {londonLight}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
 const summer=londonLight(new Date('2026-06-21T12:00:00Z')),winter=londonLight(new Date('2026-12-21T12:00:00Z'));
 assert(summer.altitude>60&&winter.altitude<17,'Seasonal solar altitude must change');
 assert.equal(summer.londonTime,'13:00');assert.equal(winter.londonTime,'12:00');
 for(const date of ['2026-06-21T00:00:00Z','2026-12-21T00:00:00Z'])assert.equal(londonLight(new Date(date)).night,1);
 let dawn=false;
 for(let m=0;m<1440;m++){
  const date=new Date(Date.UTC(2026,10,7,0,m)),x=londonLight(date),y=londonLight(new Date(+date+60000));
  assert(Math.abs(x.day+x.evening+x.night-1)<1e-9);
  assert([x.day,x.evening,x.night].every(v=>v>=0&&v<=1));
  assert(Math.abs(x.night-y.night)<.1&&Math.abs(x.day-y.day)<.1,'Minute transitions must be gradual');
  if(date.getUTCHours()<12&&x.altitude>0&&x.altitude<2){dawn=true;assert(x.evening>.9);assert.equal(x.label,'Sunrise');}
 }
 assert(dawn,'London dawn should be represented');
 for(const phase of ['day','evening','night']){const x=londonLight(new Date('2026-11-07T00:00:00Z'),phase);assert.equal(x[phase],1);assert(x.preview);}
 const html=fs.readFileSync(path.join(root,'outputs/restored-original/exchange-home-preserved.html'),'utf8');
 for(const href of ['/investment-research.html','/posts.html','/aurora/','/education.html','/about.html'])assert(html.includes(`href="${href}"`));
 assert.equal((html.match(/data-exchange-index=/g)||[]).length,5);
 assert(html.includes('noscript')&&html.includes('view=static'));
 for(const name of ['day','evening','night'])assert(fs.statSync(path.join(root,`assets/exchange-home/atrium-${name}.webp`)).size>10000);
 for(const filename of fs.readdirSync(path.join(root,'assets/exchange-home')).filter(f=>f.endsWith('.js'))){
  const result=spawnSync(process.execPath,['--input-type=module','--check'],{input:fs.readFileSync(path.join(root,'assets/exchange-home',filename))});
  assert.equal(result.status,0,filename+': '+result.stderr);
 }
 console.log('PASS: London seasonal/day-night timing, GMT/BST, smooth lighting weights, previews, five page destinations, fallback, local backgrounds and module syntax.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
