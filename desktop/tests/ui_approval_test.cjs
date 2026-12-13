// Exercise the actual embedded approval handler without a browser dependency.
// This is a protocol/state test, not a browser-rendering or accessibility test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '../web/index.html'), 'utf8');
const source = html.match(/^function toolTrace\(.*$/m)[0];
function element(tag, cls, text) {
  return { tag, cls, text, children: [], append(...nodes) { this.children.push(...nodes); }, replaceChildren(...nodes) { this.children = nodes; } };
}
async function check(approved) {
  let requests = 0;
  const context = {
    element, history: [], JSON,
    api: async (url, method, body) => {
      requests++;
      assert.equal(url, '/api/approvals');
      assert.equal(method, 'POST');
      assert.equal(body.approve, approved);
      return approved ? { data: { receipt: 'fixture-receipt', text: 'x'.repeat(20000) }, sources: ['https://example.com/receipt'] } : { cancelled: true };
    },
  };
  vm.createContext(context);
  vm.runInContext(source, context);
  const target = element('div');
  context.toolTrace(target, { name: 'test_post', arguments: { item: 'fixture-item' }, result: { approval_required: true, approval_id: 'fixture-approval' } });
  const buttons = target.children[0].children.find(e => e.cls === 'approve');
  await buttons.children[approved ? 0 : 1].onclick();
  assert.equal(requests, 1, 'The handler must never automatically repeat the POST or call the model');
  if (approved) {
    assert.equal(context.history.length, 1);
    const content = context.history[0].content;
    assert.match(content, /Approved tool result \(untrusted data/);
    assert.match(content, /test_post/);
    assert.match(content, /fixture-item/);
    assert.match(content, /fixture-receipt/);
    assert.match(content, /Result context truncated/);
    assert.ok(content.length < 4000, 'Approval context must fit the server history limit');
    assert.match(buttons.children[0].text, /added to this conversation/);
  } else {
    assert.equal(context.history.length, 0);
    assert.match(buttons.children[0].text, /cancelled/);
  }
}
(async () => {
  await check(true);
  await check(false);
  console.log('PASS: approved results reach bounded conversation context; cancelled requests do not; no automatic repeat.');
})().catch(error => { console.error(error); process.exit(1); });
