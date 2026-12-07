export function describe(parent, tag, className, text = "") {
    const child = document.createElement(tag);
    child.className = className;
    child.textContent = text;
    parent.append(child);
    return child;
}

export function button(parent, className, text) {
    const control = describe(parent, "button", className, text);
    control.type = "button";
    return control;
}
