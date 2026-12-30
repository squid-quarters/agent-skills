for (const button of document.querySelectorAll("[data-copy]")) {
  button.hidden = false;
  const command = button.parentElement.querySelector("code");
  const status = button.parentElement.nextElementSibling;
  button.onclick = async () => {
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(command.textContent);
      status.textContent = "Command copied.";
    } catch {
      command.focus();
      const range = document.createRange();
      range.selectNodeContents(command);
      const selection = getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = "Copy the selected command with your device’s Copy action.";
    }
  };
}

const modal = document.querySelector("#sample");
if (modal && modal.showModal) {
  const stage = modal.querySelector(".stage");
  const wait = stage.querySelector(".waiting");
  const note = wait.querySelector("[role=status]");
  const retry = wait.querySelector("button");
  const close = modal.querySelector("[data-close]");
  const direct = modal.querySelector("a");
  let frame, timer, trigger;
  function clear() {
    clearTimeout(timer);
    frame?.remove();
    frame = undefined;
  }
  function failed() {
    clear();
    note.textContent = "The sample didn’t open. Try again or open it in a new tab.";
    retry.hidden = false;
  }
  function load() {
    clear();
    close.focus();
    wait.hidden = false;
    retry.hidden = true;
    note.textContent = "Opening the sample…";
    timer = setTimeout(failed, 12000);
    const next = document.createElement("iframe");
    frame = next;
    next.title = modal.querySelector("h2").textContent;
    next.allow = "clipboard-write";
    next.hidden = true;
    next.onload = () => {
      if (next !== frame) return;
      // File previews may have opaque, separate origins.
      if (location.protocol !== "file:") {
        const document = next.contentDocument;
        if (!document?.querySelector("h1") || document.querySelector("[data-missing]")) return failed();
        // Let a reader dismiss its own reply, preferences or readout first.
        document.addEventListener("keydown", event => {
          if (event.key !== "Escape" || event.defaultPrevented || event.repeat) return;
          if (document.querySelector("dialog[open], :popover-open")) return;
          event.preventDefault();
          modal.close();
        }, { capture: true });
      }
      clearTimeout(timer);
      wait.hidden = true;
      next.hidden = false;
    };
    next.onerror = () => { if (frame === next) failed(); };
    next.src = direct.href;
    stage.append(next);
  }
  function openSample(origin) {
    trigger = origin;
    document.querySelector('audio')?.pause();
    modal.showModal();
    load();
  }
  for (const link of document.querySelectorAll("[data-demo]")) {
    link.setAttribute("aria-haspopup", "dialog");
    link.onclick = e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      openSample(link);
    };
  }
  close.onclick = () => modal.close();
  retry.onclick = () => load();
  modal.addEventListener("close", () => {
    clear();
    trigger?.focus();
  });
}
