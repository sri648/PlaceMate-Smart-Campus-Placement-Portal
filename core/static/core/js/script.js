document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.querySelector("#adminSidebar");
    const overlay = document.querySelector(".sidebar-overlay");
    const openSidebar = function () {
        if (!sidebar) return;
        sidebar.classList.add("open");
        if (overlay) overlay.classList.add("open");
        document.body.classList.add("menu-open");
    };
    const closeSidebar = function () {
        if (!sidebar) return;
        sidebar.classList.remove("open");
        if (overlay) overlay.classList.remove("open");
        document.body.classList.remove("menu-open");
    };

    document.querySelectorAll("[data-sidebar-toggle]").forEach(function (button) {
        button.addEventListener("click", openSidebar);
    });
    document.querySelectorAll("[data-sidebar-close]").forEach(function (button) {
        button.addEventListener("click", closeSidebar);
    });
    window.addEventListener("resize", function () {
        if (window.innerWidth >= 992) closeSidebar();
    });

    document.querySelectorAll(".nav-item-link").forEach(function (link) {
        link.addEventListener("click", function () {
            document.querySelectorAll(".nav-item-link").forEach(function (item) { item.classList.remove("active"); });
            link.classList.add("active");
            if (window.innerWidth < 992) closeSidebar();
        });
    });

    document.querySelectorAll("[data-dropdown]").forEach(function (button) {
        button.addEventListener("click", function (event) {
            event.stopPropagation();
            const target = document.getElementById(button.dataset.dropdown);
            if (!target) return;
            document.querySelectorAll(".topbar-dropdown.open").forEach(function (menu) {
                if (menu !== target) menu.classList.remove("open");
            });
            target.classList.toggle("open");
            button.setAttribute("aria-expanded", String(target.classList.contains("open")));
        });
    });
    document.addEventListener("click", function () {
        document.querySelectorAll(".topbar-dropdown.open").forEach(function (menu) { menu.classList.remove("open"); });
        document.querySelectorAll("[data-dropdown]").forEach(function (button) { button.setAttribute("aria-expanded", "false"); });
    });

    const darkButton = document.querySelector("[data-dark-mode]");
    if (localStorage.getItem("placemate-theme") === "dark") document.body.classList.add("dark-mode");
    if (darkButton) {
        const syncDarkIcon = function () {
            const icon = darkButton.querySelector("i");
            if (icon) icon.className = document.body.classList.contains("dark-mode") ? "bi bi-sun" : "bi bi-moon";
        };
        syncDarkIcon();
        darkButton.addEventListener("click", function () {
            document.body.classList.toggle("dark-mode");
            localStorage.setItem("placemate-theme", document.body.classList.contains("dark-mode") ? "dark" : "light");
            syncDarkIcon();
        });
    }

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

    const quickModalElement = document.querySelector("#quickActionModal");
    if (quickModalElement && window.bootstrap) {
        const quickModal = new window.bootstrap.Modal(quickModalElement);
        document.querySelectorAll("[data-quick-action]").forEach(function (button) {
            button.addEventListener("click", function () {
                const title = quickModalElement.querySelector("#quickActionTitle");
                const message = quickModalElement.querySelector("#quickActionMessage");
                if (title) title.textContent = button.dataset.quickAction || "Quick Action";
                if (message) message.textContent = button.dataset.message || "This action is ready for Django integration.";
                quickModal.show();
            });
        });
    }

    const searchOverlay = document.querySelector("#dashboardSearchOverlay");
    const searchInput = document.querySelector("#dashboardSearchInput");
    document.querySelectorAll("[data-dashboard-search]").forEach(function (button) {
        button.addEventListener("click", function () {
            if (!searchOverlay) return;
            searchOverlay.classList.add("open");
            searchOverlay.setAttribute("aria-hidden", "false");
            if (searchInput) setTimeout(function () { searchInput.focus(); }, 50);
        });
    });
    document.querySelectorAll("[data-search-close]").forEach(function (button) {
        button.addEventListener("click", function () {
            if (!searchOverlay) return;
            searchOverlay.classList.remove("open");
            searchOverlay.setAttribute("aria-hidden", "true");
        });
    });
    if (searchOverlay) searchOverlay.addEventListener("click", function (event) {
        if (event.target === searchOverlay) {
            searchOverlay.classList.remove("open");
            searchOverlay.setAttribute("aria-hidden", "true");
        }
    });

    document.querySelectorAll(".needs-validation").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        });
    });

    const jobSearch = document.querySelector("#jobSearch");
    const jobLocation = document.querySelector("#jobLocation");
    const jobType = document.querySelector("#jobType");
    const jobCategory = document.querySelector("#jobCategory");
    const jobCards = document.querySelectorAll("#jobResults .job-card");
    function filterJobs() {
        const search = jobSearch ? jobSearch.value.trim().toLowerCase() : "";
        jobCards.forEach(function (card) {
            const textMatches = !search || card.textContent.toLowerCase().includes(search);
            const locationMatches = !jobLocation || !jobLocation.value || card.dataset.location === jobLocation.value;
            const typeMatches = !jobType || !jobType.value || card.dataset.type === jobType.value;
            const categoryMatches = !jobCategory || !jobCategory.value || card.dataset.category === jobCategory.value;
            card.hidden = !(textMatches && locationMatches && typeMatches && categoryMatches);
        });
    }
    [jobSearch, jobLocation, jobType, jobCategory].forEach(function (control) {
        if (control) control.addEventListener(control.tagName === "INPUT" ? "input" : "change", filterJobs);
    });
});
