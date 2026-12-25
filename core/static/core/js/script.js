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

    const revealElements = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(function (entries, revealObserver) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });

        revealElements.forEach(function (element) {
            observer.observe(element);
        });
    } else {
        revealElements.forEach(function (element) {
            element.classList.add("is-visible");
        });
    }

    document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
        anchor.addEventListener("click", function (event) {
            const targetId = anchor.getAttribute("href");
            if (!targetId || targetId === "#") return;

            const target = document.querySelector(targetId);
            if (target) {
                event.preventDefault();
                target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        });
    });

    const backToTop = document.querySelector(".back-to-top");
    if (backToTop) {
        window.addEventListener("scroll", function () {
            backToTop.classList.toggle("visible", window.scrollY > 450);
        }, { passive: true });

        backToTop.addEventListener("click", function () {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    const imageActionModalElement = document.querySelector("#imageActionModal");
    if (imageActionModalElement && window.bootstrap) {
        const imageActionModal = new window.bootstrap.Modal(imageActionModalElement);
        const modalTitle = imageActionModalElement.querySelector("#imageActionModalTitle");
        const modalContent = imageActionModalElement.querySelector("#imageActionModalContent");

        const openImageAction = function (action) {
            if (!action) return;
            modalTitle.textContent = action.dataset.title || "PlaceMate Details";
            modalContent.textContent = action.dataset.content || "Explore more placement opportunities.";
            imageActionModal.show();
        };

        document.querySelectorAll("[data-image-action]").forEach(function (action) {
            action.addEventListener("click", function () {
                openImageAction(action);
            });

            if (action.classList.contains("company-action-card")) {
                action.addEventListener("keydown", function (event) {
                    if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        openImageAction(action);
                    }
                });
            }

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
                if (control) {
                    control.addEventListener(control.tagName === "INPUT" ? "input" : "change", filterJobs);
                }
            });
        });
    }
});
