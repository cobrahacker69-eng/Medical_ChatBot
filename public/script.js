document.addEventListener("DOMContentLoaded", () => {
    const textarea = document.querySelector("textarea[name='symptoms']");
    const chips = document.querySelectorAll(".chip");
    const samples = document.querySelectorAll(".sample-case");

    if (textarea) {
        textarea.addEventListener("focus", () => {
            document.body.classList.add("is-writing");
        });

        textarea.addEventListener("blur", () => {
            document.body.classList.remove("is-writing");
        });

        chips.forEach((chip) => {
            chip.addEventListener("click", () => {
                const value = chip.textContent.trim().toLowerCase();
                const current = textarea.value.trim();
                const nextValue = current ? `${current}, ${value}` : value;
                if (nextValue.length <= textarea.maxLength) {
                    textarea.value = nextValue;
                }
                textarea.focus();
            });
        });

        samples.forEach((sample) => {
            sample.addEventListener("click", () => {
                textarea.value = sample.dataset.text || "";
                textarea.focus();
            });
        });
    }
});
