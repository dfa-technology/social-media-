const { chromium, devices } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const ctx=await b.newContext({...devices['iPhone 14 Pro']});
 const p=await ctx.newPage(); await p.goto('https://upward-khaki-quail-11.hostingersite.com/',{waitUntil:'networkidle'});
 await p.waitForTimeout(5000);
 const H=await p.evaluate(()=>document.documentElement.scrollHeight); console.log('H',H);
 let i=0; for(let y=0;y<Math.min(H,9000);y+=500){ await p.mouse.wheel(0,500); await p.waitForTimeout(900); await p.screenshot({path:`mob/m_${String(i++).padStart(2,'0')}.png`}); }
 await b.close();})();
