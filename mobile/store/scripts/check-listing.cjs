#!/usr/bin/env node
// Checks the store listing text against App Store / Google Play limits and
// the words we agreed not to use. Run: node mobile/store/scripts/check-listing.cjs
const fs = require('fs');
const path = require('path');

const store = path.join(__dirname, '..');
const problems = [];
const report = [];
const len = (s) => [...s].length; // count characters, not UTF-16 units
const BANNED = /\b(unlock|unlocks|elevate|game-changer|seamless|seamlessly|leverage|delve)\b/i;

function check(label, value, max) {
  const n = len(value);
  report.push(`${label.padEnd(44)} ${String(n).padStart(4)} / ${max}`);
  if (n > max) problems.push(`${label} is ${n} characters (limit ${max})`);
  if (BANNED.test(value)) problems.push(`${label} uses a banned word: ${value.match(BANNED)[0]}`);
  if (!value.trim()) problems.push(`${label} is empty`);
}

const cfg = JSON.parse(fs.readFileSync(path.join(store, 'store.config.json'), 'utf8'));
for (const [locale, info] of Object.entries(cfg.apple.info)) {
  check(`ios ${locale} title`, info.title, 30);
  check(`ios ${locale} subtitle`, info.subtitle, 30);
  check(`ios ${locale} promoText`, info.promoText, 170);
  check(`ios ${locale} description`, info.description, 4000);
  check(`ios ${locale} releaseNotes`, info.releaseNotes, 4000);
  const kw = info.keywords.join(',');
  check(`ios ${locale} keywords (joined)`, kw, 100);
  if (info.keywords.some((k) => k !== k.trim())) problems.push(`ios ${locale} keywords have spaces around commas`);
}

const play = path.join(store, 'fastlane', 'metadata', 'android');
for (const locale of fs.readdirSync(play)) {
  const read = (f) => fs.readFileSync(path.join(play, locale, f), 'utf8');
  check(`play ${locale} title`, read('title.txt'), 30);
  check(`play ${locale} short_description`, read('short_description.txt'), 80);
  check(`play ${locale} full_description`, read('full_description.txt'), 4000);
  check(`play ${locale} changelog`, read(path.join('changelogs', 'default.txt')), 500);
}

console.log(report.join('\n'));
if (problems.length) {
  console.error('\nListing problems:\n- ' + problems.join('\n- '));
  process.exit(1);
}
console.log('\nAll listing fields are within limits.');
