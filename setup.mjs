import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const source = 'https://github.com/gerasenkovaleksey-blip/content-agent.git';
const mode = process.argv[2];
const targetArg = process.argv[3];
if (!['claude', 'codex', 'both'].includes(mode) || !targetArg) {
  console.error('Usage: node setup.mjs claude|codex|both <new-project-directory>');
  process.exit(1);
}
const target = path.resolve(targetArg);
if (fs.existsSync(target)) throw new Error('Target already exists: ' + target);
execFileSync('git', ['clone', '--depth', '1', source, target], { stdio: 'inherit' });
const rev = execFileSync('git', ['-C', target, 'rev-parse', 'HEAD'], {encoding:'utf8'}).trim();
const targets = [];
if (mode !== 'codex') targets.push(['.claude/skills', '.claude/skills']);
if (mode !== 'claude') targets.push(['.codex/skills', '.agents/skills']);
for (const [starter, dest] of targets) {
  const dst = path.join(target,dest);
  fs.mkdirSync(dst,{recursive:true});
  for (const base of [starter, 'skills']) {
    const from = path.join(target,base);
    if (!fs.existsSync(from)) throw new Error('Missing skill source: '+from);
    for (const entry of fs.readdirSync(from,{withFileTypes:true})) {
      if (!entry.isDirectory() || !fs.existsSync(path.join(from,entry.name,'SKILL.md'))) continue;
      const to = path.join(dst,entry.name);
      if (!fs.existsSync(to)) fs.cpSync(path.join(from,entry.name),to,{recursive:true,errorOnExist:true,force:false});
    }
  }
  const skills = fs.readdirSync(dst).filter(n=>fs.existsSync(path.join(dst,n,'SKILL.md')));
  if (!skills.includes('unpacking') || !skills.includes('installer')) throw new Error('Starter skills missing in '+dest);
  console.log(dest+': '+skills.join(', '));
}
// Retain attribution while pointing installation/update references at the workshop fork.
for (const rel of ['.claude/skills/installer/SKILL.md','.codex/skills/installer/SKILL.md','.agents/skills/installer/SKILL.md','README.md','obnovit-agenta.sh']) {
  const file = path.join(target,rel);
  if (!fs.existsSync(file)) continue;
  const before = fs.readFileSync(file,'utf8');
  const after = before.replaceAll('github.com/mcdenil-skills/content-agent','github.com/gerasenkovaleksey-blip/content-agent');
  if (after !== before) fs.writeFileSync(file,after,'utf8');
}
fs.writeFileSync(path.join(target,'WORKSHOP-SOURCE.md'),'Original: https://github.com/mcdenil-skills/content-agent\nWorkshop fork: '+source+'\nCommit: '+rev+'\n');
fs.rmSync(path.join(target,'.git'),{recursive:true,force:true});
console.log('Installed in: '+target);
console.log('Source revision: '+rev);
console.log('Open the project in your agent and start a new session.');
