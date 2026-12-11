/* Ajuste do ícone à altura do bloco de texto, como no cabeçalho do AHP. */
(() => {
    const desktop = window.matchMedia('(min-width: 769px)');

    for (const group of document.querySelectorAll('.page-hero__grupo')) {
        const icon = group.querySelector('.page-hero__icon');
        const text = group.querySelector('.page-hero__texto');

        function resizeIcon() {
            const height = text.offsetHeight;
            if (desktop.matches && height && icon.offsetHeight !== height) {
                icon.style.setProperty('--page-hero-icon-size', height + 'px');
            }
        }

        resizeIcon();
        if ('ResizeObserver' in window) {
            new ResizeObserver(resizeIcon).observe(text);
        } else {
            window.addEventListener('resize', resizeIcon);
            if (document.fonts) document.fonts.ready.then(resizeIcon);
        }
        desktop.addEventListener('change', resizeIcon);
    }
})();
