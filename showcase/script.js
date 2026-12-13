const menu = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#navigation');
function closeMenu() {
  menu.setAttribute('aria-expanded', 'false');
  navigation.classList.remove('is-open');
}
menu.addEventListener('click', () => {
  const open = menu.getAttribute('aria-expanded') !== 'true';
  menu.setAttribute('aria-expanded', String(open));
  navigation.classList.toggle('is-open', open);
});
navigation.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    closeMenu();
    menu.focus();
  }
});
window.matchMedia('(min-width: 761px)').addEventListener('change', event => {
  if (event.matches) closeMenu();
});

const screenshot = document.querySelector('#hero-screen');
document.querySelectorAll('[data-theme]').forEach(button => {
  button.addEventListener('click', () => {
    const theme = button.dataset.theme;
    screenshot.src = `assets/dashboard-${theme}.webp`;
    screenshot.alt = `Ultron's real Windows dashboard in ${theme} mode, showing activity, startup approvals, and the connected local service`;
    document.querySelectorAll('[data-theme]').forEach(option => {
      option.setAttribute('aria-pressed', String(option === button));
    });
  });
});

const video = document.querySelector('#demo-video');
const status = document.querySelector('#video-status');
async function playDemo(time) {
  document.querySelector('#demo').scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
  if (typeof time === 'number') {
    if (video.readyState > 0) video.currentTime = time;
    else video.addEventListener('loadedmetadata', () => { video.currentTime = time; }, { once: true });
  }
  try {
    await video.play();
    status.textContent = typeof time === 'number' ? `Playing the walkthrough from ${time} seconds.` : 'Playing the Ultron desktop walkthrough.';
  } catch {
    status.textContent = 'Use the video play control to start the walkthrough.';
  }
}
document.querySelectorAll('[data-play-demo]').forEach(link => {
  link.addEventListener('click', event => {
    event.preventDefault();
    history.replaceState(null, '', '#demo');
    void playDemo();
  });
});
document.querySelectorAll('[data-time]').forEach(button => {
  button.addEventListener('click', () => { void playDemo(Number(button.dataset.time)); });
});
video.addEventListener('error', () => {
  status.textContent = 'The video could not be loaded. You can also find the MP4 in the GitHub release assets.';
});
