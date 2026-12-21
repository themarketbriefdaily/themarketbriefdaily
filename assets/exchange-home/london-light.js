// Approximate solar position at London, independent of the visitor's timezone.
// NOAA fractional-year solar declination / equation-of-time method.
// Used for an artistic environment, not weather or astronomical navigation.
export function londonLight(date=new Date(), preview='') {
 const hour=date.getUTCHours()+date.getUTCMinutes()/60+date.getUTCSeconds()/3600;
 const day=(Date.UTC(date.getUTCFullYear(),date.getUTCMonth(),date.getUTCDate())-Date.UTC(date.getUTCFullYear(),0,0))/86400000;
 const gamma=2*Math.PI/365*(day-1+(hour-12)/24);
 const eq=229.18*(.000075+.001868*Math.cos(gamma)-.032077*Math.sin(gamma)-.014615*Math.cos(2*gamma)-.040849*Math.sin(2*gamma));
 const dec=.006918-.399912*Math.cos(gamma)+.070257*Math.sin(gamma)-.006758*Math.cos(2*gamma)+.000907*Math.sin(2*gamma)-.002697*Math.cos(3*gamma)+.00148*Math.sin(3*gamma);
 const lat=51.5074*Math.PI/180,ha=((hour*60+eq+4*(-.1278))/4-180)*Math.PI/180;
 const altitude=Math.asin(Math.sin(lat)*Math.sin(dec)+Math.cos(lat)*Math.cos(dec)*Math.cos(ha))*180/Math.PI;
 const smooth=(a,b,x)=>{const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t);};
 let night=1-smooth(-7,-1,altitude),daylight=smooth(1,13,altitude);
 if(['day','evening','night'].includes(preview)){night=preview==='night'?1:0;daylight=preview==='day'?1:0;}
 const evening=Math.max(0,1-night-daylight);
 const label=night>.6?'Night':daylight>.6?'Daylight':Math.sin(ha)<0?'Sunrise':'Sunset';
 return {day:daylight,evening,night,warmth:evening*.72+night,altitude,label,preview:['day','evening','night'].includes(preview),londonTime:new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',hour:'2-digit',minute:'2-digit'}).format(date)};
}
