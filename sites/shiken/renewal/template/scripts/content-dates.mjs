// The day each page's words last changed, for <lastmod> in the sitemap and dateModified in the structured data.
// Source: the newest commit of the page's own JSON file (legacy/, chugaku/, koukou/, shikaku/), else the dates written in that file.
// The build day is never used here: a sitemap whose dates all move every day tells a search engine nothing.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';

const run=promisify(execFile);
export const FOLDERS=['legacy','chugaku','koukou','shikaku'];
const DAY=/^\d{4}-\d{2}-\d{2}$/;

// output of `git log --format=@%cs --name-only --relative` (newest commit first) -> {'legacy/a.json':'2026-12-01'}
export function parseLog(text){
 const out={};let day='';
 for(const line of String(text).split(/\r?\n/)){
  if(line.startsWith('@')){day=line.slice(1);continue;}
  if(line&&DAY.test(day)&&!out[line])out[line]=day;
 }
 return out;
}

// {} when there is no history to read: no git, or a shallow clone (there every file would carry the day of the one commit)
export async function gitDates(dir){
 try{
  const shallow=await run('git',['rev-parse','--is-shallow-repository'],{cwd:dir});
  if(shallow.stdout.trim()!=='false')return {};
  const log=await run('git',['log','--format=@%cs','--name-only','--relative','--',...FOLDERS],{cwd:dir,maxBuffer:100*1024*1024});
  return parseLog(log.stdout);
 }catch{return {};}
}

// the newest of the known days, never later than today; '' when none is known
export function newest(days,today){
 const known=days.filter(d=>typeof d==='string'&&DAY.test(d)).sort();
 if(!known.length)return '';
 const last=known[known.length-1];
 return last>today?today:last;
}

// pathname -> day, for the pages made from one JSON file and for the lists of those files
export function pageDates({legacy,chugaku,koukou,shikaku},git,today){
 const out={},all=[];
 for(const [folder,items,prefix] of [['legacy',legacy,'/'],['chugaku',chugaku,'/chugaku/'],['koukou',koukou,'/koukou/'],['shikaku',shikaku,'/shikaku/']]){
  const days=[];
  for(const [key,d] of Object.entries(items||{})){
   const slug=d.slug||key;
   const day=newest([git[`${folder}/${key}.json`],d.published,d.checked],today);
   if(!day)continue;
   out[`${prefix}${slug}/`]=day;days.push(day);
  }
  all.push(...days);
  if(folder!=='legacy'&&days.length)out[prefix]=newest(days,today);
 }
 if(all.length){out['/']=newest(all,today);out['/yomimono/']=out['/'];}
 return out;
}
