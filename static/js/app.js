/* Global helper scripts: CSRF, toast messages, password eye toggle, and Video Coming-Soon modal */

function getCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute('content') : '';
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const el = document.createElement('div');
  el.className = 'toast';
  if (type === 'danger') el.style.borderColor = 'rgba(239,68,68,0.6)';
  if (type === 'success') el.style.borderColor = 'rgba(16,185,129,0.6)';
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.25s ease';
    setTimeout(() => el.remove(), 260);
  }, 3800);
}

// Show / Hide Password Eye Toggle
function togglePasswordVisibility(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const icon = btn.querySelector('i');
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) {
      icon.classList.remove('fa-eye');
      icon.classList.add('fa-eye-slash');
    }
    btn.setAttribute('aria-label', 'Hide password');
    btn.setAttribute('title', 'Hide password');
  } else {
    input.type = 'password';
    if (icon) {
      icon.classList.remove('fa-eye-slash');
      icon.classList.add('fa-eye');
    }
    btn.setAttribute('aria-label', 'Show password');
    btn.setAttribute('title', 'Show password');
  }
}

// Video Feature Locked Popup Modal
function openVideoLockedModal(event) {
  if (event) event.preventDefault();
  const modal = document.getElementById('video-locked-modal');
  if (modal) modal.classList.add('open');
}

function closeVideoLockedModal() {
  const modal = document.getElementById('video-locked-modal');
  if (modal) modal.classList.remove('open');
}

// Delete a saved check
async function deleteAnalysis(analysisId, rowElement) {
  if (!confirm('Are you sure you want to delete this record and its saved files?')) return;
  try {
    const resp = await fetch(`/api/analyses/${analysisId}`, {
      method: 'DELETE',
      headers: { 'X-CSRF-Token': getCsrfToken() },
    });
    const data = await resp.json();
    if (!resp.ok) {
      showToast(data.error || 'Could not delete this check.', 'danger');
      return;
    }
    showToast('Record deleted successfully.', 'success');
    if (rowElement) {
      rowElement.remove();
    } else {
      window.location.href = '/history';
    }
  } catch (err) {
    showToast('Network error while deleting record.', 'danger');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  // Close modal when clicking outside or pressing Escape
  const videoModal = document.getElementById('video-locked-modal');
  if (videoModal) {
    videoModal.addEventListener('click', (e) => {
      if (e.target === videoModal) closeVideoLockedModal();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeVideoLockedModal();
    });
  }

  // Tab switcher
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-tab');
      const group = btn.closest('.tabs-container') || document;
      group.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      group.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      const panel = group.querySelector(`#${target}`);
      if (panel) panel.classList.add('active');
    });
  });

  // Password strength bar on Register page
  const pwInput = document.getElementById('reg-password');
  const pwBar = document.getElementById('pw-strength-bar');
  const pwLabel = document.getElementById('pw-strength-label');
  if (pwInput && pwBar && pwLabel) {
    pwInput.addEventListener('input', () => {
      const val = pwInput.value;
      let score = 0;
      if (val.length >= 8) score += 25;
      if (/[A-Z]/.test(val)) score += 25;
      if (/[0-9]/.test(val)) score += 25;
      if (/[^A-Za-z0-9]/.test(val)) score += 25;
      pwBar.style.width = `${score}%`;
      pwBar.className = 'progress-bar-fill ' + (score >= 75 ? 'success' : score >= 50 ? 'warning' : 'danger');
      pwLabel.textContent = score >= 75 ? 'Strong password' : score >= 50 ? 'Medium password' : 'Weak (use at least 8 characters)';
    });
  }
});
