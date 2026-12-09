/* Drag-and-drop upload & animated multi-stage pipeline controller for Image & Video Analysis */

document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('analysis-upload-form');
  if (!form) return;

  const endpoint = form.getAttribute('data-endpoint');
  const mediaType = form.getAttribute('data-media-type');
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('file-input');
  const previewBox = document.getElementById('preview-box');
  const previewMedia = document.getElementById('preview-media');
  const fileMetaText = document.getElementById('file-meta-text');
  const submitBtn = document.getElementById('analyze-submit-btn');
  const errorBox = document.getElementById('upload-error');
  const steps = Array.from(document.querySelectorAll('.pipeline-step'));

  let selectedFile = null;

  function showError(msg) {
    if (!errorBox) return;
    errorBox.textContent = msg;
    errorBox.style.display = 'flex';
  }

  function clearError() {
    if (!errorBox) return;
    errorBox.style.display = 'none';
  }

  function handleFile(file) {
    clearError();
    if (!file) return;
    selectedFile = file;
    const sizeKB = (file.size / 1024).toFixed(1);
    const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
    fileMetaText.textContent = `${file.name}  •  ${file.size > 1024 * 1024 ? sizeMB + ' MB' : sizeKB + ' KB'}`;

    const url = URL.createObjectURL(file);
    if (mediaType === 'image') {
      previewMedia.innerHTML = `<img src="${url}" alt="Upload preview">`;
    } else {
      previewMedia.innerHTML = `<video src="${url}" controls muted></video>`;
    }
    previewBox.style.display = 'block';
    submitBtn.disabled = false;
  }

  dropzone.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', (e) => handleFile(e.target.files[0]));

  ['dragenter', 'dragover'].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach((ev) => {
    dropzone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
    });
  });

  dropzone.addEventListener('drop', (e) => {
    const file = e.dataTransfer.files[0];
    if (file) {
      fileInput.files = e.dataTransfer.files;
      handleFile(file);
    }
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    clearError();
    if (!selectedFile) {
      showError('Please choose a valid file before running analysis.');
      return;
    }

    submitBtn.disabled = true;
    const origText = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Running Forensic Pipeline...';

    // Animate pipeline stages progressively while backend executes
    let stepIdx = 0;
    steps.forEach((s) => s.classList.remove('active', 'done'));
    if (steps[0]) steps[0].classList.add('active');

    const stepTimer = setInterval(() => {
      if (stepIdx < steps.length - 1) {
        steps[stepIdx].classList.remove('active');
        steps[stepIdx].classList.add('done');
        stepIdx += 1;
        steps[stepIdx].classList.add('active');
      }
    }, 750);

    try {
      const formData = new FormData(form);
      formData.set('file', selectedFile);
      formData.set('csrf_token', getCsrfToken());

      const resp = await fetch(endpoint, {
        method: 'POST',
        headers: { 'X-CSRF-Token': getCsrfToken() },
        body: formData,
      });
      const data = await resp.json();
      clearInterval(stepTimer);

      if (!resp.ok) {
        steps.forEach((s) => s.classList.remove('active', 'done'));
        showError(data.error || 'Analysis rejected or failed.');
        submitBtn.disabled = false;
        submitBtn.innerHTML = origText;
        return;
      }

      steps.forEach((s) => {
        s.classList.remove('active');
        s.classList.add('done');
      });
      showToast('Analysis completed! Loading evidence workbench...', 'success');
      setTimeout(() => {
        window.location.href = data.redirect_url;
      }, 350);
    } catch (err) {
      clearInterval(stepTimer);
      steps.forEach((s) => s.classList.remove('active', 'done'));
      showError('Network error communicating with detection engine.');
      submitBtn.disabled = false;
      submitBtn.innerHTML = origText;
    }
  });
});
