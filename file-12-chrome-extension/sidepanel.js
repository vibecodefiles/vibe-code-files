const $ = (id) => document.getElementById(id);
let port;

function setStatus(text, isError = false) {
  $('status').textContent = text;
  $('status').className = isError ? 'error' : '';
}

function setBusy(busy) {
  document.querySelectorAll('#summarize, #ask button').forEach((b) => { b.disabled = busy; });
}

// This function runs inside the web page.
function readPage() {
  const selected = window.getSelection().toString().trim();
  if (selected) return selected;
  const main = document.querySelector('article') || document.querySelector('main') || document.body;
  const skip = 'nav, footer, aside, script, style, noscript, [hidden], [aria-hidden="true"]';
  const walker = document.createTreeWalker(main, NodeFilter.SHOW_TEXT);
  const text = [];
  while (walker.nextNode()) {
    const el = walker.currentNode.parentElement;
    if (!el || el.closest(skip) || !el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    text.push(walker.currentNode.textContent.replace(/\s+/g, ' '));
  }
  return text.join(' ').replace(/ +/g, ' ').trim();
}

async function run(prompt) {
  setBusy(true);
  $('answer').textContent = '';
  $('copy').hidden = true;
  setStatus('Reading the page...');

  let pageText;
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readPage });
    pageText = result;
  } catch {
    setBusy(false);
    return setStatus('I cannot read this page yet. Click the Page Helper icon in the toolbar and try again. Chrome blocks some pages, such as its own settings.', true);
  }
  if (!pageText) { setBusy(false); return setStatus('I could not find any text on this page.', true); }

  setStatus('Thinking...');
  port?.disconnect();
  port = chrome.runtime.connect({ name: 'page-helper' }); // a new line for every request
  port.onMessage.addListener((msg) => {
    if (msg.type === 'chunk') { setStatus('Writing...'); $('answer').textContent += msg.text; return; }
    setBusy(false);
    setStatus(msg.type === 'error' ? msg.text : 'Done', msg.type === 'error');
    $('copy').hidden = !$('answer').textContent;
  });
  port.onDisconnect.addListener(() => { setBusy(false); setStatus('The connection dropped. Please try again.', true); });
  port.postMessage({ prompt, pageText });
}

$('summarize').addEventListener('click', () => run('Summarize this page in one sentence, then list the 3 most important points.'));
$('ask').addEventListener('submit', (e) => {
  e.preventDefault();
  const question = $('question').value.trim();
  if (question) run(question);
});
$('copy').addEventListener('click', async () => {
  await navigator.clipboard.writeText($('answer').textContent);
  setStatus('Copied');
});
$('save').addEventListener('click', async () => {
  await chrome.storage.local.set({ apiKey: $('key').value.trim() });
  $('key').value = '';
  $('settings').open = false;
  setStatus('Key saved on this computer');
});
