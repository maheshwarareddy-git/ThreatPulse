// static/js/i18n.js

const supportedLangs = ['en', 'es', 'fr'];
const defaultLang = 'en';

async function fetchTranslations(lang) {
    try {
        const response = await fetch(`/static/lang/${lang}.json`);
        if (!response.ok) {
            throw new Error(`Could not load translations for ${lang}`);
        }
        return await response.json();
    } catch (error) {
        console.error('i18n error:', error);
        return {};
    }
}

async function setLanguage(lang) {
    if (!supportedLangs.includes(lang)) {
        lang = defaultLang;
    }

    const translations = await fetchTranslations(lang);
    localStorage.setItem('tv_lang', lang);

    // Apply translations to data-i18n attributes
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (translations[key]) {
            // Check if element is an input placeholder
            if (el.tagName === 'INPUT' && el.type === 'url') {
                // If we also want to translate placeholders, we could use data-i18n-placeholder
                // For now, simple textContent replacement
            } else {
                el.textContent = translations[key];
            }
        }
    });

    // Handle elements with embedded HTML spans (like Threat<span class="text-accent-cyan">Vision</span>)
    // Actually, we'll try to keep branding constant and just translate buttons/nav links.

    // Update language selector dropdown if it exists on page
    const langSelector = document.getElementById('langSelector');
    if (langSelector) {
        langSelector.value = lang;
    }

    // Update language selector mobile dropdown if it exists on page
    const langSelectorMobile = document.getElementById('langSelectorMobile');
    if (langSelectorMobile) {
        langSelectorMobile.value = lang;
    }

    // Update document language
    document.documentElement.lang = lang;
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    let currentLang = localStorage.getItem('tv_lang') || navigator.language.split('-')[0];
    if (!supportedLangs.includes(currentLang)) {
        currentLang = defaultLang;
    }

    setLanguage(currentLang);

    const langSelector = document.getElementById('langSelector');
    if (langSelector) {
        langSelector.addEventListener('change', (e) => {
            setLanguage(e.target.value);
        });
    }

    const langSelectorMobile = document.getElementById('langSelectorMobile');
    if (langSelectorMobile) {
        langSelectorMobile.addEventListener('change', (e) => {
            setLanguage(e.target.value);
        });
    }
});
