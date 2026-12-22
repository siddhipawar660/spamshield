const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let mode = 'login', msgType = 'email', historyItems = [];

async function api(path, opts = {}) {
  const res = await fetch(path, { method: opts.method || 'GET', credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' }, body: opts.body ? JSON.stringify(opts.body) : undefined });
  const data = await res.json().catch(() => ({ error: `Server error (${res.status}) - check the Flask terminal` }));
  if (!res.ok) throw new Error(data.error || 'Something went wrong');
  return data;
}
function toast(t) { const el = $('#toast'); el.textContent = t; el.classList.add('show'); setTimeout(() => el.classList.remove('show'), 2200); }

/* ---------- Page 1: Login / Register / Forgot password ---------- */
const resetToken = new URLSearchParams(location.search).get('token');
const MODES = {
  login:    { t: 'Welcome back', s: 'Log in to continue', b: 'Log in', sw: 'New here?', sl: 'Create an account', next: 'register' },
  register: { t: 'Create your account', s: 'Sign up to start detecting spam', b: 'Sign up', sw: 'Already have an account?', sl: 'Log in', next: 'login' },
  forgot:   { t: 'Forgot password?', s: "Enter your email and we'll send you a reset link", b: 'Send reset link', sw: 'Remembered it?', sl: 'Back to log in', next: 'login' },
  reset:    { t: 'Set a new password', s: 'Choose a new password for your account', b: 'Reset password', sw: '', sl: 'Back to log in', next: 'login' }
};
function setMode(m) {
  mode = m; const c = MODES[m];
  $('#auth-title').textContent = c.t; $('#auth-sub').textContent = c.s; $('#auth-btn').textContent = c.b;
  $('#auth-switch-text').textContent = c.sw; $('#auth-switch').textContent = c.sl;
  $('#name-wrap').classList.toggle('hidden', m !== 'register');
  $('#email-wrap').classList.toggle('hidden', m === 'reset');
  $('#pass-wrap').classList.toggle('hidden', m === 'forgot');
  $('#pass2-wrap').classList.toggle('hidden', m !== 'reset');
  $('#forgot-link').classList.toggle('hidden', m === 'forgot' || m === 'reset');
  $('#pass-label').textContent = m === 'reset' ? 'New password' : 'Password';
  $('#a-email').required = m !== 'reset'; $('#a-pass').required = m !== 'forgot'; $('#a-pass2').required = m === 'reset';
  $('#auth-err').textContent = ''; $('#auth-ok').textContent = '';
}
$('#auth-switch').onclick = e => { e.preventDefault(); if (mode === 'reset') history.replaceState(null, '', '/'); setMode(MODES[mode].next); };
$('#forgot-link').onclick = e => { e.preventDefault(); setMode('forgot'); };
$('#auth-form').onsubmit = async e => {
  e.preventDefault(); $('#auth-err').textContent = ''; $('#auth-ok').textContent = '';
  const email = $('#a-email').value, pass = $('#a-pass').value;
  try {
    if (mode === 'forgot') {
      const d = await api('/api/forgot', { method: 'POST', body: { email } });
      $('#auth-ok').innerHTML = esc(d.message) + (d.reset_link
        ? `<br><b>Demo mode (no email server set):</b> <a href="${esc(d.reset_link)}">Click here to reset your password</a>` : '');
      return;
    }
    if (mode === 'reset') {
      if (pass !== $('#a-pass2').value) throw new Error('Passwords do not match');
      await api('/api/reset', { method: 'POST', body: { token: resetToken, password: pass } });
      history.replaceState(null, '', '/'); setMode('login'); $('#a-pass').value = '';
      $('#auth-ok').textContent = '✅ Password changed! Please log in with your new password.';
      return;
    }
    const body = { email, password: pass, name: $('#a-name').value };
    const d = await api(mode === 'login' ? '/api/login' : '/api/register', { method: 'POST', body });
    enterApp(d.user);
  } catch (err) { $('#auth-err').textContent = err.message; }
};
$('#logout').onclick = async () => { await api('/api/logout', { method: 'POST' }); location.reload(); };

function enterApp(u) {
  $('#view-login').classList.add('hidden'); $('#app').classList.remove('hidden');
  $('#u-name').textContent = u.name; $('#u-email').textContent = u.email; $('#u-avatar').textContent = u.name[0].toUpperCase();
  go('dashboard');
}

/* ---------- Navigation ---------- */
function go(v) {
  $$('.view').forEach(x => x.classList.add('hidden')); $('#view-' + v).classList.remove('hidden');
  $$('.nav').forEach(n => n.classList.toggle('active', n.dataset.view === v));
  if (v === 'dashboard') loadStats();
  if (v === 'history') loadHistory();
  if (v === 'project') renderProject();
}
$$('.nav').forEach(n => n.onclick = () => go(n.dataset.view));

/* ---------- Page 2: Dashboard ---------- */
$$('.seg-btn').forEach(b => b.onclick = () => {
  msgType = b.dataset.type; $$('.seg-btn').forEach(x => x.classList.toggle('active', x === b));
});
const SAMPLES = {
  email: "URGENT: Your bank account has been suspended!!! Verify your password immediately at http://secure-bank-login.xyz to avoid permanent closure. You also won a FREE $500 gift card.",
  sms: "Congratulations! You have won a free cash prize of $1000. Reply YES now to claim your reward. Offer expires tonight!"
};
$('#sample').onclick = () => $('#msg').value = SAMPLES[msgType];
$('#clear').onclick = () => { $('#msg').value = ''; $('#result').innerHTML = '<div class="placeholder">🔍<p>Your result will appear here.</p></div>'; };
$('#analyze').onclick = async () => {
  const btn = $('#analyze'); $('#dash-err').textContent = ''; btn.disabled = true; btn.textContent = 'Analyzing...';
  try {
    const r = await api('/api/predict', { method: 'POST', body: { message: $('#msg').value, type: msgType } });
    const cls = r.is_spam ? 'spam' : 'ham';
    $('#result').innerHTML = `
      <div class="verdict ${cls}"><span class="big">${r.is_spam ? '🚫' : '✅'}</span>
        <div><h3>${r.is_spam ? 'This is SPAM' : 'This looks SAFE'}</h3><small>${msgType.toUpperCase()} message analysed</small></div></div>
      <div class="between"><b>Confidence</b><b>${r.confidence}%</b></div>
      <div class="bar ${cls}" style="margin:8px 0 18px"><i style="width:${r.confidence}%"></i></div>
      <b>Why?</b><ul class="reasons">${r.reasons.map(x => `<li>• ${esc(x)}</li>`).join('')}</ul>`;
    loadStats();
  } catch (err) { $('#dash-err').textContent = err.message; }
  btn.disabled = false; btn.textContent = 'Analyze message';
};
async function loadStats() {
  const s = await api('/api/stats'); const t = +s.total, sp = +s.spam;
  $('#s-total').textContent = t; $('#s-spam').textContent = sp; $('#s-ham').textContent = t - sp;
  $('#s-rate').textContent = (t ? Math.round(sp / t * 100) : 0) + '%';
}

/* ---------- Page 3: History ---------- */
async function loadHistory() { historyItems = (await api('/api/history')).items; renderHistory(); }
function renderHistory() {
  const f = $('#h-filter').value;
  const rows = historyItems.filter(i => f === 'all' || (f === 'spam' && i.is_spam) || (f === 'ham' && !i.is_spam) || i.msg_type === f);
  $('#h-empty').classList.toggle('hidden', rows.length > 0);
  $('#h-body').innerHTML = rows.map(i => `<tr>
    <td class="small muted">${esc(i.created_at)}</td>
    <td><span class="badge t">${i.msg_type.toUpperCase()}</span></td>
    <td class="msg" title="${esc(i.message)}">${esc(i.message)}</td>
    <td><span class="badge ${i.is_spam ? 'spam' : 'ham'}">${i.is_spam ? 'SPAM' : 'SAFE'}</span></td>
    <td>${i.confidence}%</td>
    <td><button class="del" data-id="${i.id}" title="Delete">🗑️</button></td></tr>`).join('');
  $$('.del').forEach(b => b.onclick = async () => { await api('/api/history/' + b.dataset.id, { method: 'DELETE' }); toast('Deleted'); loadHistory(); });
}
$('#h-filter').onchange = renderHistory;
$('#h-clear').onclick = async () => { if (confirm('Delete all history?')) { await api('/api/history', { method: 'DELETE' }); toast('History cleared'); loadHistory(); } };

/* ---------- Page 4: Project status (edit this list to match your project) ---------- */
const PROJECT = {
  'Completed': ['Project idea & requirements', 'PostgreSQL schema (users, predictions)', 'Flask REST API', 'Login / register with hashed passwords', 'Hybrid ML + rule spam model', 'Dashboard (Email & SMS check)', 'History page with filter & delete', 'Professional UI design', 'Forgot / reset password'],
  'In progress': ['Training on a larger dataset (SMS Spam Collection)', 'Testing with real emails & SMS', 'Project report & documentation'],
  'Pending': ['Deploy to Render / Railway', 'Export history as CSV', 'Admin panel & user roles', 'Email-header analysis']
};
function renderProject() {
  const cls = { 'Completed': 'done', 'In progress': 'prog', 'Pending': 'todo' };
  const icon = { 'Completed': '✅', 'In progress': '🔧', 'Pending': '⏳' };
  const total = Object.values(PROJECT).flat().length, pct = Math.round(PROJECT['Completed'].length / total * 100);
  $('#p-pct').textContent = pct + '%'; $('#p-bar').style.width = pct + '%';
  $('#p-cols').innerHTML = Object.entries(PROJECT).map(([k, v]) => `<div class="card col">
    <h3>${k} <span class="pill ${cls[k]}">${v.length}</span></h3>
    <ul>${v.map(x => `<li>${icon[k]} <span>${x}</span></li>`).join('')}</ul></div>`).join('');
}

/* ---------- Boot ---------- */
(async () => {
  if (resetToken) { setMode('reset'); $('#view-login').classList.remove('hidden'); return; }
  try { const { user } = await api('/api/me'); user ? enterApp(user) : $('#view-login').classList.remove('hidden'); }
  catch { $('#view-login').classList.remove('hidden'); }
})();
