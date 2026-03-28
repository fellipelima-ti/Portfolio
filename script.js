// ===== Navegação ativa baseada no scroll =====
const sections = document.querySelectorAll('section[id]');

function updateActiveNav() {
    const scrollY = window.scrollY;
    let activeSet = false;
    
    sections.forEach(section => {
        const sectionHeight = section.offsetHeight;
        const sectionTop = section.offsetTop - 120;
        const sectionId = section.getAttribute('id');
        const navLink = document.querySelector(`.nav-links a[href="#${sectionId}"]`);
        
        if (navLink && scrollY > sectionTop && scrollY <= sectionTop + sectionHeight) {
            document.querySelectorAll('.nav-links a').forEach(link => link.classList.remove('active'));
            navLink.classList.add('active');
            activeSet = true;
        }
    });
    
    if (!activeSet && scrollY < 300) {
        document.querySelectorAll('.nav-links a').forEach(link => link.classList.remove('active'));
        const heroLink = document.querySelector('.nav-links a[href="#hero"]');
        if (heroLink) heroLink.classList.add('active');
    }
}

window.addEventListener('scroll', updateActiveNav);
updateActiveNav();

// ===== Botão voltar ao topo =====
const backToTop = document.querySelector('.back-to-top');

window.addEventListener('scroll', () => {
    if (window.scrollY > 500) {
        backToTop?.classList.add('visible');
    } else {
        backToTop?.classList.remove('visible');
    }
});

backToTop?.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
});

// ===== Menu Mobile =====
const navToggle = document.querySelector('.nav-toggle');
const navLinks = document.querySelector('.nav-links');

navToggle?.addEventListener('click', () => {
    navToggle.classList.toggle('active');
    navLinks?.classList.toggle('active');
    document.body.style.overflow = navLinks?.classList.contains('active') ? 'hidden' : '';
});

// Fechar menu ao clicar em um link
navLinks?.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
        navToggle?.classList.remove('active');
        navLinks?.classList.remove('active');
        document.body.style.overflow = '';
    });
});

// ===== Navbar scroll effect =====
const navbar = document.querySelector('.navbar');

window.addEventListener('scroll', () => {
    if (window.scrollY > 50) {
        navbar?.classList.add('scrolled');
    } else {
        navbar?.classList.remove('scrolled');
    }
});

// ===== Animação de entrada nas seções =====
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.classList.add('visible');
        }
    });
}, observerOptions);

// Elementos para animar
document.querySelectorAll('.section-title, .skill-card, .timeline-item, .about-content, .about-image, .contact-content, .certification-card').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
    observer.observe(el);
});

// Projetos com animação em sequência (staggered)
document.querySelectorAll('.project-card').forEach((el, i) => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(30px) scale(0.98)';
    el.style.transition = `opacity 0.7s ease ${i * 0.15}s, transform 0.7s cubic-bezier(0.34, 1.56, 0.64, 1) ${i * 0.15}s`;
    observer.observe(el);
});

// Header dos projetos
document.querySelectorAll('.projects-header').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.6s ease 0.1s, transform 0.6s ease 0.1s';
    observer.observe(el);
});

// Adicionar classe visible com estilos
const style = document.createElement('style');
style.textContent = `
    .visible {
        opacity: 1 !important;
        transform: translateY(0) !important;
    }
    .project-card.visible {
        transform: translateY(0) scale(1) !important;
    }
`;
document.head.appendChild(style);
