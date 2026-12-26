document.addEventListener("DOMContentLoaded", function () {
    const menuToggle = document.querySelector("[data-mobile-menu='toggle']");
    const navigation = document.querySelector("#primaryNavigation");

    if (menuToggle && navigation) {
        menuToggle.addEventListener("click", function () {
            const isOpen = navigation.classList.toggle("show");
            menuToggle.setAttribute("aria-expanded", String(isOpen));
            menuToggle.setAttribute("aria-label", isOpen ? "Close navigation" : "Open navigation");
            document.body.classList.toggle("menu-open", isOpen);
        });
        navigation.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                if (window.innerWidth < 992) {
                    navigation.classList.remove("show");
                    menuToggle.setAttribute("aria-expanded", "false");
                    menuToggle.setAttribute("aria-label", "Open navigation");
                    document.body.classList.remove("menu-open");
                }
            });
        });
        window.addEventListener("resize", function () {
            if (window.innerWidth >= 992) {
                navigation.classList.remove("show");
                document.body.classList.remove("menu-open");
                menuToggle.setAttribute("aria-expanded", "false");
            }
        });
    }

    const navigationLinks = document.querySelectorAll("[data-nav-target]");
    function setActiveNavigation(targetId) {
        navigationLinks.forEach(function (link) {
            link.classList.toggle("active", link.dataset.navTarget === targetId);
        });
    }
    navigationLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            setActiveNavigation(link.dataset.navTarget);
        });
    });
    const initialTarget = window.location.hash ? window.location.hash.substring(1) : "home";
    setActiveNavigation(initialTarget);

    const sections = document.querySelectorAll("#home,#students,#companies,#jobs,#features,#about");
    if ("IntersectionObserver" in window && sections.length) {
        const sectionObserver = new IntersectionObserver(function (entries) {
            const visible = entries
                .filter(function (entry) { return entry.isIntersecting; })
                .sort(function (a, b) { return b.intersectionRatio - a.intersectionRatio; });
            if (visible.length) setActiveNavigation(visible[0].target.id);
        }, { rootMargin: "-20% 0px -55% 0px", threshold: [0.05, 0.2, 0.4] });
        sections.forEach(function (section) { sectionObserver.observe(section); });
    }

    document.querySelectorAll('a[href^="#"], a[href*="#"]').forEach(function (anchor) {
        anchor.addEventListener("click", function (event) {
            const hashIndex = anchor.href.indexOf("#");
            if (hashIndex < 0) return;
            const targetId = anchor.href.substring(hashIndex);
            if (targetId === "#") return;
            const target = document.querySelector(targetId);
            if (target) {
                event.preventDefault();
                target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        });
    });

    const revealElements = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.08 });
        revealElements.forEach(function (element) { observer.observe(element); });
    } else {
        revealElements.forEach(function (element) { element.classList.add("is-visible"); });
    }

    const backToTop = document.querySelector(".back-to-top");
    if (backToTop) {
        window.addEventListener("scroll", function () {
            backToTop.classList.toggle("visible", window.scrollY > 450);
        }, { passive: true });
        backToTop.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    document.querySelectorAll(".needs-validation").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const password = form.querySelector("#registerPassword");
            const confirmation = form.querySelector("#confirmPassword");
            if (password && confirmation && password.value !== confirmation.value) {
                confirmation.setCustomValidity("Passwords do not match.");
            } else if (confirmation) {
                confirmation.setCustomValidity("");
            }
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        });
    });

    const jobSearch = document.querySelector("#jobSearch");
    const jobLocation = document.querySelector("#jobLocation");
    const jobCategory = document.querySelector("#jobCategory");
    const jobCards = document.querySelectorAll("#jobResults .job-row, #jobResults .job-card");
    function filterJobs() {
        const search = jobSearch ? jobSearch.value.trim().toLowerCase() : "";
        jobCards.forEach(function (card) {
            const textMatches = !search || card.textContent.toLowerCase().includes(search);
            const locationMatches = !jobLocation || !jobLocation.value || card.dataset.location === jobLocation.value;
            const categoryMatches = !jobCategory || !jobCategory.value || card.dataset.category === jobCategory.value;
            card.hidden = !(textMatches && locationMatches && categoryMatches);
        });
    }
    [jobSearch, jobLocation, jobCategory].forEach(function (control) {
        if (control) control.addEventListener(control.tagName === "INPUT" ? "input" : "change", filterJobs);
    });

    document.querySelectorAll("[data-image-action='apply']").forEach(function (button) {
        button.addEventListener("click", function () {
            const existing = document.querySelector("#frontendActionNotice");
            if (existing) existing.remove();
            const notice = document.createElement("div");
            notice.id = "frontendActionNotice";
            notice.className = "frontend-action-notice";
            notice.setAttribute("role", "status");
            notice.textContent = "Application submission is ready for Django integration.";
            document.body.appendChild(notice);
            setTimeout(function () { notice.remove(); }, 4000);
        });
    });

    const applyModalElement = document.querySelector("#applyModal");
    if (applyModalElement && window.bootstrap) {
        const applyModal = new window.bootstrap.Modal(applyModalElement);
        document.querySelectorAll("[data-apply-action]").forEach(function (button) {
            button.addEventListener("click", function () {
                const title = applyModalElement.querySelector("#applyModalTitle");
                const text = applyModalElement.querySelector("#applyModalText");
                if (title) title.textContent = "Apply for " + button.dataset.applyAction;
                if (text) text.textContent = "Your PlaceMate application workflow for " + button.dataset.applyAction + " is ready for Django integration.";
                applyModal.show();
            });
        });
    }

    if (window.location.hash) {
        const target = document.querySelector(window.location.hash);
        if (target) setTimeout(function () { target.scrollIntoView({ behavior: "smooth", block: "start" }); }, 100);
    }
});
