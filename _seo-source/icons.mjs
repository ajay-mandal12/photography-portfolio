import {chromium} from '/home/claude/tools/node_modules/playwright/index.mjs';
import fs from 'fs';
const out='/home/claude/seo/out';fs.mkdirSync(out,{recursive:true});
const cam=(bg,fg,acc,ring,scale,r,pad)=>`<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 48 48"><rect width="48" height="48" rx="${r}" fill="${bg}"/><g transform="translate(${24-24*scale} ${24-24*scale+pad}) scale(${scale})"><path d="M10 9.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2V12H10z" fill="${fg}"/><rect x="3" y="11" width="42" height="29" rx="6.5" fill="${fg}"/><circle cx="24" cy="25.5" r="11" fill="${bg}"/><circle cx="24" cy="25.5" r="7.6" fill="${fg}"/><circle cx="24" cy="25.5" r="3.4" fill="${acc}"/><circle cx="21.6" cy="23.1" r="1.2" fill="${bg}"/><circle cx="38.5" cy="16.5" r="1.7" fill="${bg}"/></g></svg>`;
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox']});
const p=await b.newPage({viewport:{width:512,height:512}});
async function png(svg,size,name){await p.setViewportSize({width:size,height:size});await p.setContent(`<body style="margin:0;background:transparent">${svg.replace('width="512" height="512"',`width="${size}" height="${size}"`)}</body>`);await p.screenshot({path:`${out}/${name}`,omitBackground:true,clip:{x:0,y:0,width:size,height:size}});}
const fav=cam('#100E0C','#F4EFE6','#E4461E','',0.92,11,-0.4);
fs.writeFileSync(`${out}/favicon.svg`,fav.replace(' width="512" height="512"',''));
for(const s of [16,32,48,96,192,512])await png(fav,s,`favicon-${s}.png`);
await png(cam('#100E0C','#F4EFE6','#E4461E','',0.8,0,0),180,'apple-touch-icon.png');
await png(cam('#100E0C','#F4EFE6','#E4461E','',0.62,0,0),512,'maskable-512.png');
await b.close();
