/* ============================================================
   Advanced School Management System – Main JavaScript
   ============================================================ */

document.addEventListener('DOMContentLoaded', function () {

  // ── Sidebar Toggle (Desktop) ────────────────────────────────
  const sidebar       = document.getElementById('sidebar');
  const mainWrapper   = document.getElementById('mainWrapper');
  const sidebarToggle = document.getElementById('sidebarToggle');
  const mobileToggle  = document.getElementById('mobileToggle');
  const overlay       = document.getElementById('sidebarOverlay');

  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', function () {
      sidebar.classList.toggle('collapsed');
      mainWrapper && mainWrapper.classList.toggle('expanded');
    });
  }

  // ── Sidebar Toggle (Mobile) ─────────────────────────────────
  function openSidebar()  { sidebar && sidebar.classList.add('open'); overlay && overlay.classList.add('open'); }
  function closeSidebar() { sidebar && sidebar.classList.remove('open'); overlay && overlay.classList.remove('open'); }

  if (mobileToggle)  mobileToggle.addEventListener('click', openSidebar);
  if (overlay)       overlay.addEventListener('click', closeSidebar);

  // ── Live Date in Topbar ─────────────────────────────────────
  const dateEl = document.getElementById('currentDate');
  if (dateEl) {
    const update = () => {
      const now = new Date();
      dateEl.textContent = now.toLocaleDateString('en-PK', {
        weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'
      });
    };
    update();
    setInterval(update, 60000);
  }

  // ── Auto-dismiss Flash Messages ─────────────────────────────
  document.querySelectorAll('.flash-alert').forEach(function (el) {
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .5s'; setTimeout(() => el.remove(), 500); }, 4000);
  });

  // ── Attendance Buttons ──────────────────────────────────────
  document.querySelectorAll('.att-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const row    = this.closest('.att-row');
      const group  = this.dataset.type;
      row.querySelectorAll('.att-btn').forEach(b => b.classList.remove('active'));
      this.classList.add('active');
      const hiddenInput = row.querySelector('input[name="att_status"]');
      if (hiddenInput) hiddenInput.value = this.dataset.value;
    });
  });

  // ── Save Attendance (AJAX) ──────────────────────────────────
  const saveAttBtn = document.getElementById('saveAttendanceBtn');
  if (saveAttBtn) {
    saveAttBtn.addEventListener('click', function () {
      const date    = document.getElementById('att_date')?.value;
      const classId = document.getElementById('att_class')?.value;
      const records = [];

      document.querySelectorAll('.att-row').forEach(function (row) {
        const sid    = row.dataset.studentId;
        const status = row.querySelector('.att-btn.active')?.dataset.value;
        if (sid && status) records.push({ student_id: sid, status });
      });

      if (!records.length) { alert('No attendance data to save.'); return; }

      fetch('/attendance/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ date, class_id: classId, records })
      })
      .then(r => r.json())
      .then(data => {
        if (data.success) showToast(`Attendance saved for ${data.saved} students.`, 'success');
        else showToast('Error saving attendance.', 'danger');
      })
      .catch(() => showToast('Network error.', 'danger'));
    });
  }

  // ── Toast Helper ────────────────────────────────────────────
  window.showToast = function (msg, type = 'info') {
    const container = document.querySelector('.flash-container') || document.body;
    const el = document.createElement('div');
    el.className = `flash-alert flash-${type}`;
    el.innerHTML = `<i class="fas fa-info-circle"></i><span>${msg}</span>`;
    container.prepend(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .5s'; setTimeout(() => el.remove(), 500); }, 3500);
  };

  // ── Confirm Deletes ─────────────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (!confirm(this.dataset.confirm)) e.preventDefault();
    });
  });

  // ── Table Search (client-side quick filter) ─────────────────
  const quickSearch = document.getElementById('quickSearch');
  if (quickSearch) {
    quickSearch.addEventListener('input', function () {
      const q = this.value.toLowerCase();
      document.querySelectorAll('.data-table tbody tr').forEach(function (tr) {
        tr.style.display = tr.textContent.toLowerCase().includes(q) ? '' : 'none';
      });
    });
  }
});
