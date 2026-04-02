/**
 * upload.js – Handle file upload (drag-drop + browse) and notes list
 */

const dropZone = document.getElementById('drop-zone');
const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');

// ---- Drag & Drop Events ----
['dragover', 'dragenter'].forEach(evt =>
  uploadArea.addEventListener(evt, (e) => { e.preventDefault(); uploadArea.classList.add('drag-over'); }));
['dragleave', 'drop'].forEach(evt =>
  uploadArea.addEventListener(evt, (e) => { e.preventDefault(); uploadArea.classList.remove('drag-over'); }));

uploadArea.addEventListener('drop', (e) => {
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
});

// ---- Upload Function ----
function uploadFile(file) {
  const allowed = ['application/pdf', 'text/plain'];
  const ext = file.name.split('.').pop().toLowerCase();
  if (!['pdf', 'txt'].includes(ext)) {
    showResult('upload-result', '❌ Only PDF and TXT files are allowed.', 'error');
    document.getElementById('upload-result').style.display = 'block';
    return;
  }

  const formData = new FormData();
  formData.append('file', file);

  // Show progress
  document.getElementById('upload-progress').style.display = 'block';
  document.getElementById('upload-result').style.display = 'none';
  animateProgress();

  fetch('/api/upload', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      document.getElementById('progress-fill').style.width = '100%';
      setTimeout(() => {
        document.getElementById('upload-progress').style.display = 'none';
        if (data.error) {
          showResult('upload-result', '❌ ' + data.error, 'error');
        } else {
          showResult('upload-result', '✅ ' + data.message + ` (${(data.chars / 1000).toFixed(1)}k chars extracted)`, 'success');
          loadNotesList();
        }
        document.getElementById('upload-result').style.display = 'block';
      }, 400);
    })
    .catch(err => {
      document.getElementById('upload-progress').style.display = 'none';
      showResult('upload-result', '❌ Upload failed. Make sure the server is running.', 'error');
      document.getElementById('upload-result').style.display = 'block';
    });
}

function animateProgress() {
  const fill = document.getElementById('progress-fill');
  let w = 0;
  const iv = setInterval(() => {
    w = Math.min(w + Math.random() * 15, 85);
    fill.style.width = w + '%';
    if (w >= 85) clearInterval(iv);
  }, 200);
}

// ---- Notes List ----
function loadNotesList() {
  const container = document.getElementById('notes-list');
  container.innerHTML = '<p style="color:var(--text-muted)">Loading…</p>';

  fetch('/api/notes')
    .then(r => r.json())
    .then(notes => {
      if (notes.error || notes.length === 0) {
        container.innerHTML = '<p style="color:var(--text-muted)">No notes uploaded yet.</p>';
        return;
      }
      container.innerHTML = `
        <table class="notes-table">
          <thead>
            <tr>
              <th>#</th><th>Filename</th><th>Uploaded</th><th>Action</th>
            </tr>
          </thead>
          <tbody>
            ${notes.map((n, i) => `
              <tr>
                <td>${i + 1}</td>
                <td>📄 ${escapeHtml(n.filename)}</td>
                <td>${new Date(n.uploaded).toLocaleString()}</td>
                <td><button class="btn btn-danger" onclick="deleteNote(${n.id})">🗑 Delete</button></td>
              </tr>
            `).join('')}
          </tbody>
        </table>`;
    })
    .catch(() => { container.innerHTML = '<p style="color:var(--text-muted)">Could not load notes.</p>'; });
}

function deleteNote(id) {
  if (!confirm('Delete this note? The search index will be rebuilt.')) return;
  fetch(`/api/notes/${id}`, { method: 'DELETE' })
    .then(r => r.json())
    .then(() => loadNotesList())
    .catch(() => alert('Failed to delete note.'));
}

function escapeHtml(str) {
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// Initial load
loadNotesList();
