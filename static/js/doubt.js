/**
 * doubt.js – Chat-style doubt solver
 * Tracks seen sentence-keys per topic so every new question gets fresh content.
 */

const history = [];   // [{q, a}]
const seenKeys = [];   // flat list of sentence-keys shown so far this session

function sendDoubt() {
  const input = document.getElementById('doubt-input');
  const question = input.value.trim();
  if (!question) return;

  appendMessage('user', question);
  input.value = '';

  const typingId = appendTyping();

  fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      seen_sentences: seenKeys   // ← send what the user has already seen
    })
  })
    .then(r => r.json())
    .then(data => {
      removeTyping(typingId);
      const answer = data.answer || 'No answer received.';
      appendMessage('bot', answer, !data.found);
      history.push({ q: question, a: answer });

      // Store the sentence-keys returned by the server
      if (Array.isArray(data.returned_keys)) {
        data.returned_keys.forEach(k => {
          if (!seenKeys.includes(k)) seenKeys.push(k);
        });
      }

      updateHistory();
    })
    .catch(() => {
      removeTyping(typingId);
      appendMessage('bot', '❌ Could not reach the server. Please ensure Flask is running.', true);
    });
}

function appendMessage(role, text, notFound = false) {
  const container = document.getElementById('chat-messages');
  const div = document.createElement('div');
  div.className = `chat-msg ${role === 'user' ? 'user-msg' : 'bot-msg'}`;

  const avatar = role === 'user' ? '🎓' : '🤖';
  const extraClass = notFound ? ' not-found-bubble' : '';

  div.innerHTML = `
    <span class="chat-avatar">${avatar}</span>
    <div class="chat-bubble${extraClass}">${escapeAndFormat(text)}</div>`;

  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return div;
}

function appendTyping() {
  const container = document.getElementById('chat-messages');
  const id = 'typing-' + Date.now();
  const div = document.createElement('div');
  div.className = 'chat-msg bot-msg';
  div.id = id;
  div.innerHTML = `<span class="chat-avatar">🤖</span><div class="chat-bubble" style="opacity:.6">Searching notes<span class="dots">…</span></div>`;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function updateHistory() {
  const panel = document.getElementById('doubt-history');
  const list = document.getElementById('history-list');
  panel.style.display = 'block';
  list.innerHTML = history.slice().reverse().map(item => `
    <li style="border-bottom:1px solid var(--border);padding:.65rem 0;">
      <strong style="font-size:.85rem;color:var(--accent)">Q: ${escapeAndFormat(item.q)}</strong><br/>
      <span style="font-size:.85rem;color:var(--text-muted)">A: ${escapeAndFormat(item.a).substring(0, 120)}…</span>
    </li>`).join('');
}

function escapeAndFormat(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\n\n/g, '</p><p style="margin-top:.5rem">')
    .replace(/\n/g, '<br/>');
}

// Enter key support
document.getElementById('doubt-input').addEventListener('keydown', e => {
  if (e.key === 'Enter') sendDoubt();
});

