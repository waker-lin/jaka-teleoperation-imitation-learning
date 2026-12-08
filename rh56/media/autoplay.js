const videos = document.querySelectorAll('video');
const observer = new IntersectionObserver(entries => {
  entries.forEach(({target: video, isIntersecting}) => {
    video.muted = true;
    if (isIntersecting) video.play().catch(() => {});
    else video.pause();
  });
}, {threshold: 0.15});
videos.forEach(video => observer.observe(video));
