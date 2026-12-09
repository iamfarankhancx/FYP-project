/* Results Page Visual Viewer: Red-Marked Changed Areas, Original Photo, Grad-CAM Heat Map, and ELA Map */

document.addEventListener('DOMContentLoaded', () => {
  const overlayImg = document.getElementById('overlay-layer-img');
  const opacitySlider = document.getElementById('overlay-opacity-slider');
  const opacityVal = document.getElementById('overlay-opacity-val');
  const captionEl = document.getElementById('viewer-caption');
  const modeButtons = document.querySelectorAll('[data-overlay-mode]');

  if (overlayImg && opacitySlider) {
    const redMarkSrc = overlayImg.getAttribute('data-redmark-src');
    const gradcamSrc = overlayImg.getAttribute('data-gradcam-src');
    const elaSrc = overlayImg.getAttribute('data-ela-src');

    opacitySlider.addEventListener('input', () => {
      const v = opacitySlider.value;
      overlayImg.style.opacity = (v / 100).toFixed(2);
      if (opacityVal) opacityVal.textContent = `${v}%`;
    });

    modeButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        modeButtons.forEach((b) => {
          b.classList.remove('btn-primary');
          b.classList.add('btn-secondary');
        });
        btn.classList.remove('btn-secondary');
        btn.classList.add('btn-primary');

        const mode = btn.getAttribute('data-overlay-mode');
        if (mode === 'original') {
          overlayImg.style.opacity = '0';
          opacitySlider.value = 0;
          if (opacityVal) opacityVal.textContent = '0%';
          if (captionEl) captionEl.textContent = 'Showing the original picture you uploaded without any marks.';
        } else if (mode === 'redmark' && redMarkSrc) {
          overlayImg.src = redMarkSrc;
          overlayImg.style.opacity = '1';
          opacitySlider.value = 100;
          if (opacityVal) opacityVal.textContent = '100%';
          if (captionEl) captionEl.textContent = 'Red boxes and red shading point to the exact parts of this picture that look changed, edited, or computer-generated.';
        } else if (mode === 'gradcam' && gradcamSrc) {
          overlayImg.src = gradcamSrc;
          overlayImg.style.opacity = '0.85';
          opacitySlider.value = 85;
          if (opacityVal) opacityVal.textContent = '85%';
          if (captionEl) captionEl.textContent = 'Heat Map (Grad-CAM): Red and yellow areas show where the image model focused most when making its decision.';
        } else if (mode === 'ela' && elaSrc) {
          overlayImg.src = elaSrc;
          overlayImg.style.opacity = '0.95';
          opacitySlider.value = 95;
          if (opacityVal) opacityVal.textContent = '95%';
          if (captionEl) captionEl.textContent = 'Edit Map (ELA): Brighter patches can reveal regions that were saved or edited differently from the rest of the photo.';
        }
      });
    });
  }
});
