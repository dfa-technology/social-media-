const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch();
 const ctx=await b.newContext({viewport:{width:402,height:836},deviceScaleFactor:3,isMobile:true,hasTouch:true,userAgent:'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'});
 const p=await ctx.newPage(); await p.goto('https://upward-khaki-quail-11.hostingersite.com/',{waitUntil:'networkidle'});
 await p.waitForTimeout(5000);
 for(let y=0;y<3600;y+=150){await p.evaluate(y=>window.scrollTo(0,y),y);await p.waitForTimeout(200);}
 await p.evaluate(()=>window.scrollTo(0,0));await p.waitForTimeout(2500);
 const r=await p.evaluate(()=>{const h=document.querySelector('header.site-header');const a=[...h.querySelectorAll('a,button')].find(e=>/Reservieren/i.test(e.textContent));const q=a.getBoundingClientRect();return {x:q.x,y:q.y,w:q.width,h:q.height,bg:getComputedStyle(document.body).backgroundColor}});
 console.log(JSON.stringify(r));
 // header only, transparent
 await p.addStyleTag({content:'html.__h,html.__h body{background:transparent!important} html.__h body > *:not(header){visibility:hidden!important} html.__h header.site-header{visibility:visible!important}'});
 // header may be nested: make only header visible
 await p.evaluate(()=>{document.documentElement.classList.add('__h');document.querySelectorAll('body *').forEach(e=>{if(!e.closest('header.site-header')&&!e.querySelector('header.site-header'))e.style.setProperty('visibility','hidden','important');else if(e.querySelector('header.site-header'))e.style.setProperty('background','transparent','important')});});
 await p.screenshot({path:'assets/scroll/header.png',omitBackground:true,clip:{x:0,y:0,width:402,height:90}});
 await p.evaluate(()=>{document.documentElement.classList.remove('__h');document.querySelectorAll('body *').forEach(e=>{e.style.removeProperty('visibility');e.style.removeProperty('background')});document.querySelector('header.site-header').style.setProperty('visibility','hidden','important');});
 await p.waitForTimeout(500);
 let i=0;
 for(let y=0;y<=2760;y+=12){await p.evaluate(y=>window.scrollTo(0,y),y);await p.waitForTimeout(60);await p.screenshot({path:`assets/scroll/c_${String(i).padStart(3,'0')}.jpg`,type:'jpeg',quality:90});i++;}
 console.log('shots',i);
 await b.close();})();
