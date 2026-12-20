import {chromium} from '/home/claude/tools/node_modules/playwright/index.mjs';
import fs from 'fs';
const logo=fs.readFileSync('/home/claude/logo/explorelens-logo-light.svg','utf8').replace('<svg','<svg style="width:520px;display:block"').replace(/<rect width="\d+" height="\d+" fill="#100E0C"\/>/,'');
const A='/home/claude/janmo/assets/';
const im=id=>`file:///home/claude/janmo/img/${id}-800.webp`;
const html=`<style>
@font-face{font-family:H;src:url(file://${A}hanken-grotesk-latin-wght-normal.woff2);font-weight:100 900}
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#100E0C;color:#F4EFE6;font-family:H;position:relative;overflow:hidden}
.l{position:absolute;left:64px;top:150px}
.t{position:absolute;left:68px;bottom:64px;font-size:25px;letter-spacing:.02em;color:#F4EFE6cc;line-height:1.45}
.t b{color:#E4461E;font-weight:700}
.bar{position:absolute;left:68px;bottom:150px;width:56px;height:4px;background:#E4461E}
.c{position:absolute;border-radius:16px;overflow:hidden;box-shadow:0 30px 60px -20px #000c}
.c img{width:100%;height:100%;object-fit:cover;display:block}
</style><body>
<div class="l">${logo}</div><div class="bar"></div>
<div class="t">Portraits <b>·</b> Performance <b>·</b> Wildlife <b>·</b> Places</div>
<div class="c" style="left:690px;top:70px;width:230px;height:290px;rotate:-5deg"><img src="${im('p12')}"></div>
<div class="c" style="left:930px;top:40px;width:230px;height:290px;rotate:4deg"><img src="${im('p02')}"></div>
<div class="c" style="left:650px;top:340px;width:290px;height:230px;rotate:3deg"><img src="${im('p11')}"></div>
<div class="c" style="left:960px;top:350px;width:200px;height:250px;rotate:-4deg"><img src="${im('p06')}"></div>
</body>`;
fs.writeFileSync('/tmp/og.html',html);
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--allow-file-access-from-files']});
const p=await b.newPage({viewport:{width:1200,height:630}});
await p.goto('file:///tmp/og.html');await p.waitForTimeout(1500);
await p.screenshot({path:'out/og-image.jpg',type:'jpeg',quality:84});
await b.close();
