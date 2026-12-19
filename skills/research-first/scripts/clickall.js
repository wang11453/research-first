const path = require('path');
let h;
try {
  h = require(path.join(process.env.S, 'domrun.js'));
} catch (e) {
  console.log('FAIL 脚本一加载就报错：' + (e && e.message ? e.message : e));
  process.exit(1);
}
const d = h.document;
const targets = d.querySelectorAll('button, [role="button"], input[type="submit"]');
if (!targets.length) {
  console.log('页面上没有按钮');
  process.exit(0);
}
let bad = 0;
targets.forEach((el, i) => {
  const name = (el.textContent || el.getAttribute('value') || el.getAttribute('aria-label') || '第 ' + (i + 1) + ' 个').replace(/\s+/g, ' ').trim().slice(0, 20) || '第 ' + (i + 1) + ' 个';
  try {
    el.click();
    console.log('PASS ' + name);
  } catch (e) {
    bad++;
    console.log('FAIL ' + name + '：' + (e && e.message ? e.message : e));
  }
});
process.exit(bad ? 1 : 0);
