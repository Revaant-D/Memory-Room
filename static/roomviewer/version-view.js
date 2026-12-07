import { packageUrls } from "./roommath.js";
import { button, describe } from "./viewer-dom.js";

export function versionView(toolbar, listen, { setVersion, compareVersion, closeComparison }) {
    const controls = describe(toolbar, "div", "rv-versions");
    const picker = describe(controls, "select", "rv-version-picker");
    picker.setAttribute("aria-label", "Version to open or compare");
    const switchButton = button(controls, "", "Switch version");
    const compareButton = button(controls, "", "Compare");
    const catalog = new Map();
    let current;
    let comparing = false;
    controls.hidden = true;

    function updateOptions() {
        const oldSelection = picker.value;
        picker.replaceChildren();
        for (const [url, entry] of catalog) {
            if (url === current) continue;
            const option = describe(picker, "option", "", entry.label);
            option.value = url;
        }
        if ([...picker.options].some(option => option.value === oldSelection)) picker.value = oldSelection;
        controls.hidden = !current || !picker.options.length;
    }

    function addVersions(entries) {
        for (const entry of entries) {
            if (!entry.packageBaseUrl) continue;
            const urls = packageUrls(document.baseURI, entry.packageBaseUrl, entry.roomJsonUrl);
            catalog.set(urls.roomJsonUrl, { ...urls, label: entry.label });
        }
        updateOptions();
    }

    function setActive({ room, urls }) {
        current = urls.roomJsonUrl;
        catalog.set(current, { ...urls, label: room.version.label });
        updateOptions();
    }

    function setComparing(value) {
        comparing = value;
        compareButton.textContent = value ? "Close comparison" : "Compare";
        compareButton.setAttribute("aria-pressed", String(value));
    }
    setComparing(false);
    listen(picker, "change", closeComparison);
    listen(switchButton, "click", () => {
        const version = catalog.get(picker.value);
        if (version) setVersion(version.roomJsonUrl, version.packageBaseUrl);
    });
    listen(compareButton, "click", async () => {
        if (comparing) return closeComparison();
        const version = catalog.get(picker.value);
        if (!version) return;
        compareButton.disabled = true;
        try {
            await compareVersion(version.roomJsonUrl, version.packageBaseUrl);
        } finally {
            compareButton.disabled = false;
        }
    });

    return { addVersions, setActive, setComparing };
}
