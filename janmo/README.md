# ExploreLens

Static site: upload the contents of this folder to any static host (Netlify, Vercel, Cloudflare Pages, or cPanel).
- `_headers` (Netlify/Cloudflare), `vercel.json` (Vercel), `.htaccess` (Apache) set caching and security headers. Hosts compress automatically.
- Before launch, replace `https://www.your-domain.com` in index.html, sitemap.xml, robots.txt with your real domain.
- Run Lighthouse on the LIVE URL in an incognito window, not on a preview inside another website.
- Source: the site was built from a compiled bundle; the patch pipeline is in `_source/` (build.py, design.css, jstack.js, scatter.js).
