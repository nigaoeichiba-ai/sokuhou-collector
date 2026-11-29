export const examPath=id=>'/exams/'+encodeURIComponent(id)+'/';
export const guidePath=id=>'/guides/'+encodeURIComponent(id)+'/';
// A guide's chosen exam goes after '#', not '?': search engines crawled one copy of the guide for every exam (Search Console 2026-11-29: 39 such URLs).
export function fromHash(hash){return hash.replace(/^#\/exam\/([^?]+)/,(_,id)=>examPath(id)).replace(/^#\/guide\/([^?]+)\?(exam=.*)$/,(_,id,q)=>guidePath(id)+'#'+q).replace(/^#\/guide\/([^?]+)/,(_,id)=>guidePath(id)).replace(/^#\/$/,'/');}
export function routeHash(pathname,search='',hash=''){const m=pathname.match(/^\/(exams|guides)\/([^/]+)\/?$/);if(!m)return hash;const query=m[1]==='guides'&&/^#exam=/.test(hash)?'?'+hash.slice(1):search;return '#/'+(m[1]==='exams'?'exam':'guide')+'/'+m[2]+query;}
export function normalizeLinks(root=document){root.querySelectorAll('a[href]').forEach(a=>{const href=a.getAttribute('href');if(href.startsWith('#/'))a.setAttribute('href',fromHash(href));else if(/^#(calendar-section|situations|saved-section)$/.test(href))a.setAttribute('href','/'+href);});}
