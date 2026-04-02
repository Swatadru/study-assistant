/**
 * questions.js – Exam question generator
 */

function generateQuestions() {
  document.getElementById('gen-btn').disabled = true;
  document.getElementById('gen-loader').style.display = 'flex';
  document.getElementById('questions-result').style.display = 'none';

  fetch('/api/generate-questions', { method: 'POST' })
    .then(r => r.json())
    .then(data => {
      document.getElementById('gen-loader').style.display = 'none';
      document.getElementById('gen-btn').disabled = false;

      if (data.error) {
        alert(data.error);
        return;
      }

      populateList('short-questions', data.short || []);
      populateList('medium-questions', data.medium || []);
      populateList('long-questions', data.long || []);

      document.getElementById('questions-result').style.display = 'block';
      document.getElementById('questions-result').scrollIntoView({ behavior: 'smooth' });
    })
    .catch(() => {
      document.getElementById('gen-loader').style.display = 'none';
      document.getElementById('gen-btn').disabled = false;
      alert('Failed to generate questions. Is the server running?');
    });
}

function populateList(listId, items) {
  const el = document.getElementById(listId);
  if (!items.length) {
    el.innerHTML = '<li style="color:var(--text-muted)">No questions generated for this category.</li>';
    return;
  }
  el.innerHTML = items.map(item => {
    // Support both plain strings (legacy) and {question, answer} objects
    const q = (typeof item === 'object') ? item.question : item;
    const a = (typeof item === 'object' && item.answer) ? item.answer : null;

    return `
      <li class="q-item">
        <div class="q-text">${escapeHtml(q)}</div>
        ${a ? `<details class="q-answer-block">
          <summary>&#x1F4A1; Show Answer</summary>
          <div class="q-answer-body">${formatAnswer(a)}</div>
        </details>` : ''}
      </li>`;
  }).join('');
}

function printQuestions() {
  window.print();
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

/**
 * Split a multi-sentence answer into numbered bullet points.
 * Each sentence becomes its own clearly readable point.
 */
function formatAnswer(text) {
  // Split on sentence-ending punctuation followed by whitespace
  const sentences = text
    .split(/(?<=[.!?])\s+/)
    .map(s => s.trim())
    .filter(s => s.length > 0);

  if (sentences.length <= 1) {
    return escapeHtml(text);
  }

  const items = sentences.map((s, i) =>
    `<div class="ans-point"><span class="ans-num">${i + 1}.</span> ${escapeHtml(s)}</div>`
  ).join('');

  return items;
}