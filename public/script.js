document.addEventListener("DOMContentLoaded", () => {
    const textarea = document.querySelector("textarea[name='symptoms']");
    const chips = document.querySelectorAll(".chip");
    const samples = document.querySelectorAll(".sample-case");

    if (textarea) {
        const find = id => document.getElementById(id);
        const review = find("read-panel");
        const trigger = find("read-back");
        function update() {
            review.hidden = true;
            trigger.setAttribute("aria-expanded","false");
            find("word-meter").textContent = textarea.value.length + " / " + textarea.maxLength;
            trigger.disabled = !textarea.value.trim();
        }
        update();
        textarea.addEventListener("input",update);
        trigger.onclick = () => {
            review.hidden = !review.hidden;
            trigger.setAttribute("aria-expanded",String(!review.hidden));
            review.querySelector("p").textContent = textarea.value;
            if(!review.hidden)review.scrollIntoView({block:"nearest"});
        };
        review.querySelector("button").onclick = () => {update();textarea.focus();};
        find("chip-search").oninput = event => {
            const q=event.target.value.trim().toLowerCase();
            const options=[...document.querySelectorAll(".compose-tools > .chip-row button")];
            for(const el of options)el.hidden=!el.textContent.toLowerCase().includes(q);
            find("chip-note").textContent=options.every(el=>el.hidden)?"No shortcut found. Describe it in your own words above.":"";
        };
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
                    find("chip-note").textContent = "";
                } else {
                    find("chip-note").textContent = "No space left for this shortcut.";
                }
                update();
                textarea.focus();
            });
        });

        samples.forEach((sample) => {
            sample.addEventListener("click", () => {
                textarea.value = sample.dataset.text || "";
                update();
                textarea.focus();
            });
        });
    }
});
