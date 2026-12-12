/**
 * AI Resume Analyzer - Main JavaScript
 * Handles utility functions and general interactions
 *
 * NOTE: This file now includes scroll-reveal (previously a separate
 * animations.js). If you added a <script src=".../animations.js"> tag
 * to base.html earlier, remove it — it's merged in here to avoid
 * initializing the same IntersectionObserver twice.
 */

// ==================== App Init (single source of truth) ====================
// Everything used to be spread across two DOMContentLoaded listeners, and
// setupMobileMenu() re-bound the same hamburger/outside-click handlers that
// the first listener already bound — so every tap fired toggleMenu() twice
// and the menu opened and immediately closed. One init, one binding, each.

document.addEventListener('DOMContentLoaded', function () {
    setupMobileMenu();
    setupTooltips();
    setupScrollReveal();
    setupAuthForms();
    setupPasswordToggles();
    setupFlashMessages();
    setupAuthTransition();
    initializeEventListeners();
});

// ==================== Mobile Menu ====================

function setupMobileMenu() {
    const hamburger = document.getElementById('hamburger');
    const navMenu = document.getElementById('navMenu');

    if (!hamburger || !navMenu) return;

    hamburger.setAttribute('aria-expanded', 'false');
    hamburger.setAttribute('aria-controls', 'navMenu');

    hamburger.addEventListener('click', function (event) {
        event.stopPropagation();
        toggleMenu();
    });

    document.addEventListener('click', closeMenuOnClickOutside);

    // Escape key closes the menu
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') closeMenu();
    });

    // If the viewport grows back to desktop width, drop the mobile-open state
    window.addEventListener('resize', debounce(function () {
        if (window.innerWidth > 768) closeMenu();
    }, 150));
}

function toggleMenu() {
    const hamburger = document.getElementById('hamburger');
    const navMenu = document.getElementById('navMenu');
    if (!hamburger || !navMenu) return;

    const isOpen = navMenu.classList.toggle('active');
    hamburger.classList.toggle('active', isOpen);
    hamburger.setAttribute('aria-expanded', String(isOpen));
    document.body.classList.toggle('menu-open', isOpen);
}

function closeMenu() {
    const hamburger = document.getElementById('hamburger');
    const navMenu = document.getElementById('navMenu');
    if (!hamburger || !navMenu) return;

    hamburger.classList.remove('active');
    navMenu.classList.remove('active');
    hamburger.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('menu-open');
}

function closeMenuOnClickOutside(event) {
    const navbar = document.querySelector('.navbar');
    if (navbar && !navbar.contains(event.target)) {
        closeMenu();
    }
}

// ==================== Scroll Reveal ====================
// Fades + rises cards into view as they enter the viewport. Targets the
// same class names style.css already animates on load, so no template
// changes are needed either way.

function setupScrollReveal() {
    const targets = document.querySelectorAll(
        '.feature-card, .step, .recent-card, .stat-card, .score-card, .info-box, ' +
        '.job-card, .improvement-card, .skill-category, .section-item, .suggestion-item, .ats-issue-item'
    );

    if (!('IntersectionObserver' in window) || targets.length === 0) return;

    targets.forEach((el) => {
        el.style.animationPlayState = 'paused';
        el.style.opacity = '0';
    });

    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '';
                    entry.target.style.animationPlayState = 'running';
                    observer.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.15, rootMargin: '0px 0px -40px 0px' }
    );

    targets.forEach((el) => observer.observe(el));
}

// ==================== Utility Functions ====================

/**
 * Make API call with error handling
 */
async function apiCall(url, options = {}) {
    try {
        const response = await fetch(url, options);
        const data = await response.json();
        return { success: response.ok, data, status: response.status };
    } catch (error) {
        console.error('API Error:', error);
        return { success: false, error: error.message };
    }
}

/**
 * Format date to readable string
 */
function formatDate(dateString) {
    const options = { year: 'numeric', month: 'long', day: 'numeric' };
    return new Date(dateString).toLocaleDateString(undefined, options);
}

/**
 * Format date + time to readable string
 */
function formatTime(dateString) {
    const options = {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    };
    return new Date(dateString).toLocaleDateString(undefined, options);
}

/**
 * Show notification to user — styled to match the Editor's Desk theme:
 * dark glass toast, accent-colored left edge + icon per type, dismissible.
 */
function showNotification(message, type = 'info', duration = 3000) {
    const icons = { success: '✓', error: '✕', warning: '!', info: 'i' };

    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span class="notification-icon">${icons[type] || icons.info}</span>
        <span class="notification-message"></span>
        <button class="notification-close" aria-label="Dismiss">✕</button>
    `;
    notification.querySelector('.notification-message').textContent = message;

    if (!document.getElementById('notification-container')) {
        const container = document.createElement('div');
        container.id = 'notification-container';
        document.body.appendChild(container);
    }

    const container = document.getElementById('notification-container');
    container.appendChild(notification);

    const dismiss = () => {
        notification.classList.add('notification-out');
        setTimeout(() => notification.remove(), 250);
    };

    notification.querySelector('.notification-close').addEventListener('click', dismiss);
    const timer = setTimeout(dismiss, duration);

    // Pause auto-dismiss while the user is reading it
    notification.addEventListener('mouseenter', () => clearTimeout(timer));
}

/**
 * Validate file type
 */
function isValidFileType(file) {
    const validTypes = [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'application/msword'
    ];
    return validTypes.includes(file.type);
}

/**
 * Format file size
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Debounce function for performance
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Throttle function for performance
 */
function throttle(func, limit) {
    let inThrottle;
    return function (...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => (inThrottle = false), limit);
        }
    };
}

/**
 * Smooth scroll to element
 */
function smoothScroll(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
    }
}

/**
 * Copy text to clipboard
 */
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showNotification('Copied to clipboard!', 'success');
        return true;
    } catch (error) {
        console.error('Copy error:', error);
        showNotification('Could not copy to clipboard', 'error');
        return false;
    }
}

/**
 * Get query parameter from URL
 */
function getQueryParam(param) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(param);
}

/**
 * Animate number counter (respects reduced-motion preference)
 */
function animateCounter(element, target, duration = 1000) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        element.textContent = target;
        return;
    }

    const start = 0;
    const increment = target / (duration / 16);
    let current = start;

    const interval = setInterval(() => {
        current += increment;
        if (current >= target) {
            element.textContent = target;
            clearInterval(interval);
        } else {
            element.textContent = Math.floor(current);
        }
    }, 16);
}

/**
 * Get accent color for a score, matching the Editor's Desk palette
 * (crimson / amber / emerald instead of the old red / blue / orange / green)
 */
function getScoreColor(score) {
    if (score >= 75) return '#22d3a5'; // emerald — strong
    if (score >= 50) return '#ffb020'; // amber — needs polish
    return '#ff3b5c';                  // crimson — needs work
}

// ==================== Tooltips ====================

/**
 * Setup tooltips for elements with data-tooltip attribute
 */
function setupTooltips() {
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach((element) => {
        element.addEventListener('mouseover', function () {
            const tooltip = document.createElement('div');
            tooltip.className = 'tooltip';
            tooltip.textContent = this.getAttribute('data-tooltip');
            document.body.appendChild(tooltip);

            const rect = this.getBoundingClientRect();
            tooltip.style.left = rect.left + 'px';
            tooltip.style.top = (rect.top - tooltip.offsetHeight - 10) + 'px';
        });

        element.addEventListener('mouseout', function () {
            document.querySelectorAll('.tooltip').forEach((t) => t.remove());
        });
    });
}

/**
 * Initialize global event listeners
 */
function initializeEventListeners() {
    // Add any global event listeners here
}

// ==================== Auth & Flash Motion ====================

/**
 * Add a loading animation to native (non-AJAX) auth/profile forms: the
 * submit button switches to a spinner and a full-screen overlay fades in
 * while the browser processes the POST. Page navigation resets it.
 * Runs client-side validation FIRST — the forms carry `novalidate`, so
 * without this empty fields, bad emails, and mismatched passwords would
 * post straight to the server.
 */
function setupAuthForms() {
    document.querySelectorAll('.auth-form[method="POST"]').forEach(function (form) {
        form.addEventListener('submit', function (event) {
            const validation = validateAuthForm(form);
            if (!validation.ok) {
                event.preventDefault();
                showAuthErrors(validation.errors);
                return;
            }
            clearAuthErrors(form);

            if (form.dataset.submitting === 'true') {
                event.preventDefault();
                return;
            }
            form.dataset.submitting = 'true';

            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) setButtonLoading(submitBtn, true);

            const action = (form.getAttribute('action') || '').toLowerCase();
            let message = 'Please wait...';
            if (action.includes('login')) message = 'Logging you in...';
            else if (action.includes('register')) message = 'Creating your account...';
            showLoadingOverlay(message);
        });

        // Clear a field's error as soon as the user edits it again
        form.addEventListener('input', function (event) {
            if (event.target.getAttribute('aria-invalid') === 'true') {
                clearFieldError(event.target);
            }
        });
    });
}

/**
 * Validate an auth form based on the fields it actually contains.
 * Returns { ok, errors } where each error is { input, message }.
 */
function validateAuthForm(form) {
    const errors = [];
    const isRegister = !!form.querySelector('[name="full_name"]');

    const nameInput = form.querySelector('[name="full_name"]');
    const emailInput = form.querySelector('[name="email"]');
    const passwordInput = form.querySelector('[name="password"]');
    const confirmInput = form.querySelector('[name="confirm_password"]');

    if (nameInput && !nameInput.value.trim()) {
        errors.push({ input: nameInput, message: 'Please enter your full name.' });
    }

    if (emailInput) {
        const email = emailInput.value.trim();
        if (!email) {
            errors.push({ input: emailInput, message: 'Please enter your email address.' });
        } else if (!isValidEmail(email)) {
            errors.push({ input: emailInput, message: 'Please enter a valid email address.' });
        }
    }

    if (passwordInput) {
        if (!passwordInput.value) {
            errors.push({ input: passwordInput, message: 'Please enter your password.' });
        } else if (isRegister && passwordInput.value.length < 6) {
            errors.push({ input: passwordInput, message: 'Password must be at least 6 characters.' });
        }
    }

    if (confirmInput) {
        if (!confirmInput.value) {
            errors.push({ input: confirmInput, message: 'Please confirm your password.' });
        } else if (passwordInput && confirmInput.value !== passwordInput.value) {
            errors.push({ input: confirmInput, message: 'Passwords do not match.' });
        }
    }

    return { ok: errors.length === 0, errors: errors };
}

/** Render inline errors for every invalid field and focus the first one. */
function showAuthErrors(errors) {
    errors.forEach(function (item) {
        setFieldError(item.input, item.message);
    });
    if (errors.length > 0) errors[0].input.focus();
}

/** Mark one input invalid and append its inline message (replaces any old one). */
function setFieldError(input, message) {
    input.setAttribute('aria-invalid', 'true');

    // Anchor after the password-wrap if present, else right after the input
    const anchor = input.parentElement && input.parentElement.classList.contains('password-wrap')
        ? input.parentElement
        : input;

    let error = anchor.nextElementSibling;
    if (!error || !error.classList.contains('field-error')) {
        error = document.createElement('p');
        error.className = 'field-error';
        anchor.insertAdjacentElement('afterend', error);
    }
    error.textContent = message;
}

/** Remove the invalid state from one input. */
function clearFieldError(input) {
    input.removeAttribute('aria-invalid');
    const anchor = input.parentElement && input.parentElement.classList.contains('password-wrap')
        ? input.parentElement
        : input;
    const error = anchor.nextElementSibling;
    if (error && error.classList.contains('field-error')) {
        error.remove();
    }
}

/** Remove every inline error in a form. */
function clearAuthErrors(form) {
    form.querySelectorAll('.field-error').forEach(function (el) { el.remove(); });
    form.querySelectorAll('[aria-invalid="true"]').forEach(function (el) {
        el.removeAttribute('aria-invalid');
    });
}

/**
 * Wrap every password input with a show/hide toggle. The icon animates
 * between an open eye (masked) and a closed/lashed eye (visible) via CSS.
 */
function setupPasswordToggles() {
    const eyeSvg = `
        <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
            <path class="eye-open" d="M2 12s3.6-6.2 10-6.2S22 12 22 12s-3.6 6.2-10 6.2S2 12 2 12Z"/>
            <circle class="eye-pupil" cx="12" cy="12" r="3"/>
            <path class="eye-shut" d="M4 14.5c1.8 1.8 4.3 3 8 3s6.2-1.2 8-3"/>
        </svg>`;

    document.querySelectorAll('input[type="password"]').forEach(function (input) {
        if (input.parentElement && input.parentElement.classList.contains('password-wrap')) return;

        const wrap = document.createElement('div');
        wrap.className = 'password-wrap';
        input.parentNode.insertBefore(wrap, input);
        wrap.appendChild(input);

        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'password-toggle';
        toggle.setAttribute('aria-label', 'Show password');
        toggle.setAttribute('aria-pressed', 'false');
        toggle.innerHTML = eyeSvg;
        wrap.appendChild(toggle);

        toggle.addEventListener('click', function () {
            const reveal = input.type === 'password';
            const hadFocus = document.activeElement === input;
            const start = input.selectionStart;
            const end = input.selectionEnd;

            input.type = reveal ? 'text' : 'password';
            toggle.classList.toggle('is-visible', reveal);
            toggle.setAttribute('aria-label', reveal ? 'Hide password' : 'Show password');
            toggle.setAttribute('aria-pressed', String(reveal));

            if (hadFocus) {
                input.focus({ preventScroll: true });
                try { input.setSelectionRange(start, end); } catch (e) { /* not supported for all types */ }
            }
        });
    });
}

/**
 * Stagger flash-message entrances, auto-dismiss non-critical flashes,
 * and let the user dismiss any flash with a click.
 */
function setupFlashMessages() {
    const messages = document.querySelectorAll('.flash-message');
    if (messages.length === 0) return;

    messages.forEach(function (msg, index) {
        msg.style.animationDelay = index * 0.08 + 's';

        const dismiss = function () {
            if (msg.classList.contains('out')) return;
            msg.classList.add('out');
            setTimeout(function () { msg.remove(); }, 320);
        };

        msg.style.cursor = 'pointer';
        msg.addEventListener('click', dismiss);

        if (msg.classList.contains('flash-success') || msg.classList.contains('flash-info')) {
            setTimeout(dismiss, 5000);
        }
    });
}

/**
 * Animate between the Login and Register pages: clicking the cross-link
 * fades/slides the current page out before navigating, so the destination
 * page's fade+slide entrance reads as one continuous transition.
 */
function setupAuthTransition() {
    const container = document.querySelector('.auth-container');
    const links = document.querySelectorAll('.auth-container .auth-link');
    if (!container || links.length === 0) return;

    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    links.forEach(function (link) {
        link.addEventListener('click', function (event) {
            const href = link.getAttribute('href');
            if (!href || href.startsWith('#')) return;
            if (link.target === '_blank' || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

            event.preventDefault();

            if (reduceMotion) {
                window.location.href = href;
                return;
            }

            container.classList.add('auth-leaving');

            let navigated = false;
            const go = function () {
                if (navigated) return;
                navigated = true;
                window.location.href = href;
            };

            setTimeout(go, 400);
            container.addEventListener('animationend', go, { once: true });
        });
    });
}

// ==================== Error Handler ====================

window.addEventListener('error', function (event) {
    console.error('Error:', event.error);
    showNotification('An error occurred. Please refresh and try again.', 'error');
});

window.addEventListener('unhandledrejection', function (event) {
    console.error('Unhandled rejection:', event.reason);
    showNotification('An error occurred. Please refresh and try again.', 'error');
});

// ==================== Loading States ====================

/**
 * Show loading state on button
 */
function setButtonLoading(button, isLoading = true) {
    if (isLoading) {
        button.disabled = true;
        button.dataset.originalText = button.textContent;
        button.innerHTML = '<span class="spinner"></span> Processing...';
    } else {
        button.disabled = false;
        button.textContent = button.dataset.originalText || 'Submit';
    }
}

/**
 * Show loading overlay
 */
function showLoadingOverlay(message = 'Loading...') {
    let overlay = document.getElementById('loading-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'loading-overlay';
        overlay.className = 'loading-overlay';
        overlay.innerHTML = `
            <div class="loading-spinner">
                <div class="spinner"></div>
                <p>${message}</p>
            </div>
        `;
        document.body.appendChild(overlay);
    }
    overlay.style.display = 'flex';
}

/**
 * Hide loading overlay
 */
function hideLoadingOverlay() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

// ==================== Form Validation ====================

/**
 * Validate email
 */
function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

/**
 * Validate file size
 */
function isValidFileSize(file, maxSizeMB = 16) {
    const maxBytes = maxSizeMB * 1024 * 1024;
    return file.size <= maxBytes;
}

/**
 * Get file extension (defaults to '' when there isn't one)
 */
function getFileExtension(filename) {
    const dotIndex = filename.lastIndexOf('.');
    return dotIndex > 0 ? filename.slice(dotIndex + 1) : '';
}

// ==================== Local Storage Helpers ====================

function localStorage_set(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
        return true;
    } catch (error) {
        console.error('LocalStorage error:', error);
        return false;
    }
}

function localStorage_get(key, defaultValue = null) {
    try {
        const value = localStorage.getItem(key);
        return value ? JSON.parse(value) : defaultValue;
    } catch (error) {
        console.error('LocalStorage error:', error);
        return defaultValue;
    }
}

function localStorage_remove(key) {
    try {
        localStorage.removeItem(key);
        return true;
    } catch (error) {
        console.error('LocalStorage error:', error);
        return false;
    }
}

// ==================== Injected Styles — Editor's Desk theme ====================
// Notifications, the loading overlay, and tooltips are created dynamically,
// so they carry their own styles here rather than living in style.css.

const style = document.createElement('style');
style.innerHTML = `
    #notification-container {
        position: fixed;
        top: 24px;
        right: 24px;
        z-index: 9999;
        display: flex;
        flex-direction: column;
        gap: 10px;
        max-width: 380px;
    }

    .notification {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 14px 14px 14px 16px;
        border-radius: 10px;
        background: rgba(27, 31, 43, 0.9);
        border: 1px solid rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(16px) saturate(140%);
        box-shadow: 0 20px 50px -20px rgba(0, 0, 0, 0.7);
        color: #f6f3ec;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 13.5px;
        font-weight: 500;
        animation: notifyIn 0.35s cubic-bezier(0.22, 1, 0.36, 1);
    }

    .notification-out {
        animation: notifyOut 0.25s ease-in forwards;
    }

    .notification-icon {
        flex-shrink: 0;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'IBM Plex Mono', monospace;
        font-weight: 700;
        font-size: 12px;
    }

    .notification-message { flex: 1; line-height: 1.4; }

    .notification-close {
        flex-shrink: 0;
        background: none;
        border: none;
        color: #63616f;
        font-size: 11px;
        cursor: pointer;
        padding: 4px;
        transition: color 0.2s ease;
    }

    .notification-close:hover { color: #f6f3ec; }

    .notification-success { border-left: 3px solid #22d3a5; }
    .notification-success .notification-icon { background: rgba(34, 211, 165, 0.18); color: #22d3a5; }

    .notification-error { border-left: 3px solid #ff3b5c; }
    .notification-error .notification-icon { background: rgba(255, 59, 92, 0.18); color: #ff3b5c; }

    .notification-warning { border-left: 3px solid #ffb020; }
    .notification-warning .notification-icon { background: rgba(255, 176, 32, 0.18); color: #ffb020; }

    .notification-info { border-left: 3px solid #9d7bff; }
    .notification-info .notification-icon { background: rgba(157, 123, 255, 0.18); color: #9d7bff; }

    @keyframes notifyIn {
        from { transform: translateX(120%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }

    @keyframes notifyOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(120%); opacity: 0; }
    }

    .loading-overlay {
        position: fixed;
        inset: 0;
        background: rgba(10, 12, 17, 0.75);
        backdrop-filter: blur(6px);
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 10000;
    }

    .loading-spinner { text-align: center; color: #f6f3ec; }

    /* Override style.css's results-page .loading-spinner (padding: 110px 0),
       which otherwise pushes the overlay spinner off-center. */
    .loading-overlay .loading-spinner {
        padding: 0;
        margin: 0;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }

    .loading-spinner .spinner {
        border: 3px solid rgba(255, 255, 255, 0.15);
        border-top-color: #ff3b5c;
        border-radius: 50%;
        width: 44px;
        height: 44px;
        animation: spin 0.8s linear infinite;
        margin: 0 auto 14px;
    }

    @keyframes spin { to { transform: rotate(360deg); } }

    .tooltip {
        position: fixed;
        background: #1b1f2b;
        border: 1px solid rgba(255, 255, 255, 0.1);
        color: #f6f3ec;
        padding: 6px 12px;
        border-radius: 6px;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 12px;
        white-space: nowrap;
        z-index: 9999;
        pointer-events: none;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.6);
    }

    body.menu-open { overflow: hidden; }
`;

document.head.appendChild(style);

// ==================== Export functions for testing ====================
const resumeAnalyzerUtils = {
    apiCall,
    formatDate,
    formatTime,
    showNotification,
    isValidEmail,
    isValidFileSize,
    getFileExtension,
    animateCounter,
    getScoreColor
};