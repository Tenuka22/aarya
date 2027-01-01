// The start-with-sound dialog of a lesson. It is a native modal: opening it takes the focus into it and makes the rest
// of the page inert, and Escape closes it. Escape tells the lesson to go on without sound.
export default {
  mounted(el, ctx) {
    el.addEventListener("cancel", () => ctx.push("quiet"));
    // The dialog takes the focus itself, so the button shows no focus ring on open; Tab still reaches it.
    el.tabIndex = -1;
    if (!el.open) el.showModal();
  },
  destroyed(el) {
    if (el.open) el.close();
  },
};
