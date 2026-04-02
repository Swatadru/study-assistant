/**
 * revision.js – Quick revision content loader
 */

function loadRevision() {
  document.getElementById('rev-btn').disabled = true;
  document.getElementById('rev-loader').style.display = 'flex';
  document.getElementById('revision-content').style.display = 'none';

  fetch('/api/revision')
    .then(r => r.json())
    .then(data => {
      document.getElementById('rev-loader').style.display = 'none';
      document.getElementById('rev-btn').disabled = false;

      if (data.error) {
        alert(data.error);
        return;
      }

      fillList('key-points-list', data.key_points || []);
      fillList('definitions-list', data.definitions || []);
      fillList('concepts-list', data.concepts || []);

      document.getElementById('revision-content').style.display = 'block';
      document.getElementById('revision-content').scrollIntoView({ behavior: 'smooth' });
    })
    .catch(() => {
      document.getElementById('rev-loader').style.display = 'none';
      document.getElementById('rev-btn').disabled = false;
      alert('Failed to load revision. Is the server running?');
    });
}

function fillList(listId, items) {
  const el = document.getElementById(listId);
  if (!items.length) {
    el.innerHTML = '<li style="color:var(--text-muted)">No content found for this section.</li>';
    return;
  }
  el.innerHTML = items.map(item => `<li>${escapeHtml(item)}</li>`).join('');
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

