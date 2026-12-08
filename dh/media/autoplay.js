// Muted inline playback supports autoplay without an initial click.
const groups = [...document.querySelectorAll('[data-autoplay-group]')];
for (const group of groups) {
  for (const video of group.querySelectorAll('video')) {
    video.muted = true;
    video.defaultMuted = true;
    video.loop = true;
    video.playsInline = true;
  }
}
const observer = new IntersectionObserver(entries => {
  for (const entry of entries) {
    for (const video of entry.target.querySelectorAll('video')) {
      if (entry.isIntersecting) video.play().catch(() => {});
      else video.pause();
    }
  }
}, { threshold: 0.15 });
groups.forEach(group => observer.observe(group));
