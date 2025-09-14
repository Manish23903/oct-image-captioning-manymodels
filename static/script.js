document.addEventListener("DOMContentLoaded", function () {
    let howItWorksBtn = document.getElementById("show-how-it-works");
    let howItWorksSection = document.getElementById("how-it-works");

    if (howItWorksBtn && howItWorksSection) {
        howItWorksBtn.addEventListener("click", function (event) {
            event.preventDefault(); // Prevent the default link behavior

            // Make the section visible if it's hidden
            if (howItWorksSection.style.display === "none" || howItWorksSection.style.display === "") {
                howItWorksSection.style.display = "block";
            }

            // Smooth scroll to the section
            howItWorksSection.scrollIntoView({ behavior: "smooth" });
        });
    }
});

