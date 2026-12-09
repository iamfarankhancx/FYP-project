/* Admin Command Center interactive controls & analytics charts */

async function updateUserRole(userId, newRole) {
  try {
    const resp = await fetch(`/api/admin/users/${userId}/role`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': getCsrfToken(),
      },
      body: JSON.stringify({ role: newRole }),
    });
    const data = await resp.json();
    if (!resp.ok) {
      showToast(data.error || 'Role update failed.', 'danger');
      return;
    }
    showToast(`User role updated to ${newRole.toUpperCase()}.`, 'success');
    setTimeout(() => window.location.reload(), 500);
  } catch (e) {
    showToast('Network error updating user role.', 'danger');
  }
}

async function toggleUserActive(userId, nextState) {
  try {
    const resp = await fetch(`/api/admin/users/${userId}/status`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': getCsrfToken(),
      },
      body: JSON.stringify({ is_active: nextState }),
    });
    const data = await resp.json();
    if (!resp.ok) {
      showToast(data.error || 'Status update failed.', 'danger');
      return;
    }
    showToast(nextState ? 'User account activated.' : 'User account suspended.', 'success');
    setTimeout(() => window.location.reload(), 500);
  } catch (e) {
    showToast('Network error updating user status.', 'danger');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const trendCanvas = document.getElementById('adminTrendChart');
  const statsJsonEl = document.getElementById('admin-stats-json');
  if (trendCanvas && statsJsonEl && typeof Chart !== 'undefined') {
    try {
      const stats = JSON.parse(statsJsonEl.textContent || '{}');
      const daily = stats.daily_trend || [];
      new Chart(trendCanvas, {
        type: 'bar',
        data: {
          labels: daily.length ? daily.map((d) => d.day) : ['Today'],
          datasets: [
            {
              label: 'Analyses Submitted',
              data: daily.length ? daily.map((d) => d.cnt) : [0],
              backgroundColor: 'rgba(6, 182, 212, 0.65)',
              borderColor: '#22d3ee',
              borderWidth: 1,
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          scales: {
            y: { beginAtZero: true, ticks: { stepSize: 1, color: '#94a3b8' }, grid: { color: 'rgba(148,163,184,0.12)' } },
            x: { ticks: { color: '#94a3b8' }, grid: { display: false } },
          },
          plugins: { legend: { labels: { color: '#e2e8f0' } } },
        },
      });
    } catch (e) {}
  }

  const distCanvas = document.getElementById('adminDistChart');
  if (distCanvas && statsJsonEl && typeof Chart !== 'undefined') {
    try {
      const stats = JSON.parse(statsJsonEl.textContent || '{}');
      new Chart(distCanvas, {
        type: 'doughnut',
        data: {
          labels: ['Likely Real', 'Flagged AI / Deepfake'],
          datasets: [
            {
              data: [stats.likely_real_count || 0, stats.flagged_count || 0],
              backgroundColor: ['rgba(16, 185, 129, 0.8)', 'rgba(239, 68, 68, 0.8)'],
              borderColor: ['#10b981', '#ef4444'],
              borderWidth: 1,
            },
          ],
        },
        options: {
          responsive: true,
          plugins: { legend: { position: 'bottom', labels: { color: '#e2e8f0' } } },
        },
      });
    } catch (e) {}
  }
});
