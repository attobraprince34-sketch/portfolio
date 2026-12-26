// Runs before first paint: motion styles apply only when scripts run and motion is welcome.
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) document.documentElement.classList.add('motion');
