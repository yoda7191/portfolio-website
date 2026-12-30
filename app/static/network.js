const SVG = "http://www.w3.org/2000/svg";

function setUpNetwork(network) {
  const svg = network.querySelector(".wires");
  const status = network.querySelector("[data-network-status]");
  const tools = [...network.querySelectorAll("[data-tool]")];
  const projects = [...network.querySelectorAll("[data-project]")].map((element) => ({
    element,
    card: element.querySelector(".project-card"),
    title: element.dataset.project,
    tools: element.dataset.tools.split("|"),
  }));

  const wires = [];
  for (const button of tools) {
    for (const project of projects) {
      if (!project.tools.includes(button.dataset.tool)) continue;
      const path = document.createElementNS(SVG, "path");
      svg.append(path);
      wires.push({ button, project, path });
    }
  }

  let picked = null;

  function layOut() {
    const origin = network.getBoundingClientRect();
    for (const { button, project, path } of wires) {
      const from = button.getBoundingClientRect();
      const to = project.card.getBoundingClientRect();
      const x1 = from.right - origin.left;
      const y1 = from.top + from.height / 2 - origin.top;
      const x2 = to.left - origin.left;
      const y2 = to.top + 48 - origin.top;
      const curve = (x2 - x1) * 0.55;
      path.setAttribute("d", `M${x1},${y1} C${x1 + curve},${y1} ${x2 - curve},${y2} ${x2},${y2}`);
    }
  }

  function highlight(button) {
    for (const wire of wires) {
      const active = wire.button === button;
      wire.path.classList.toggle("is-active", active);
      if (active) svg.append(wire.path); // draw active wires on top
    }
    svg.classList.toggle("has-active", Boolean(button));
    for (const project of projects) {
      const uses = !button || project.tools.includes(button.dataset.tool);
      project.element.classList.toggle("is-muted", !uses);
      project.element.classList.toggle("is-active", Boolean(button) && uses);
    }
  }

  for (const button of tools) {
    button.addEventListener("click", () => {
      picked = picked === button ? null : button;
      for (const other of tools) other.setAttribute("aria-pressed", String(other === picked));
      highlight(picked);
      status.textContent = picked
        ? `${picked.dataset.tool} is used in ${projects
            .filter((project) => project.tools.includes(picked.dataset.tool))
            .map((project) => project.title)
            .join(" and ")}.`
        : "Showing all projects.";
    });
    button.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse") highlight(button);
    });
    button.addEventListener("pointerleave", () => highlight(picked));
  }

  new ResizeObserver(layOut).observe(network);
  document.fonts.ready.then(layOut);
}

document.querySelectorAll("[data-network]").forEach(setUpNetwork);