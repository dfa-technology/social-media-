const { chromium, devices } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const ctx=await b.newContext({...devices['iPhone 14 Pro']});
 const p=await ctx.newPage(); await p.goto('https://upward-khaki-quail-11.hostingersite.com/',{waitUntil:'networkidle'});
 for(const t of [600,1500,2500,4000,6000]){ await p.waitForTimeout(t===600?600:t-[600,1500,2500,4000,6000][[600,1500,2500,4000,6000].indexOf(t)-1]); await p.screenshot({path:`mob/top_${t}.png`}); }
 const d=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:2}); const q=await d.newPage();
 await q.goto('https://upward-khaki-quail-11.hostingersite.com/',{waitUntil:'networkidle'}); await q.waitForTimeout(6000); await q.screenshot({path:'mob/desk_hero.png'});
 await b.close();})();
