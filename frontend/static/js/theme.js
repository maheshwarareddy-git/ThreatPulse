// static/js/theme.js

function initTheme() {
    const themeIcon = document.getElementById('themeIcon');
    const themeIconMobile = document.getElementById('themeIconMobile');
    const currentTheme = localStorage.getItem('tv_theme') || 'dark';

    if (currentTheme === 'light') {
        document.documentElement.classList.add('light');
        if (themeIcon) themeIcon.className = 'fa-solid fa-sun';
        if (themeIconMobile) themeIconMobile.className = 'fa-solid fa-sun text-sm';
    } else {
        document.documentElement.classList.remove('light');
        if (themeIcon) themeIcon.className = 'fa-solid fa-moon';
        if (themeIconMobile) themeIconMobile.className = 'fa-solid fa-moon text-sm';
    }
}

function toggleTheme() {
    const isLight = document.documentElement.classList.toggle('light');
    const newTheme = isLight ? 'light' : 'dark';
    localStorage.setItem('tv_theme', newTheme);

    // Update icons
    const themeIcon = document.getElementById('themeIcon');
    const themeIconMobile = document.getElementById('themeIconMobile');

    if (isLight) {
        if (themeIcon) themeIcon.className = 'fa-solid fa-sun';
        if (themeIconMobile) themeIconMobile.className = 'fa-solid fa-sun text-sm';
    } else {
        if (themeIcon) themeIcon.className = 'fa-solid fa-moon';
        if (themeIconMobile) themeIconMobile.className = 'fa-solid fa-moon text-sm';
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    initTheme();

    const themeToggleBtn = document.getElementById('themeToggle');
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', toggleTheme);
    }

    const themeToggleMobileBtn = document.getElementById('themeToggleMobile');
    if (themeToggleMobileBtn) {
        themeToggleMobileBtn.addEventListener('click', toggleTheme);
    }
});
