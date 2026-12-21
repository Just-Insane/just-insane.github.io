const menu = document.querySelector("#menu"),
  nav = document.querySelector("#nav");
menu.onclick = () =>
  menu.setAttribute("aria-expanded", nav.classList.toggle("open"));
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && nav.classList.contains("open")) {
    menu.click();
    menu.focus();
  }
});
const query = document.querySelector("#query");
if (query) {
  let full = {},
    posts = [...document.querySelectorAll(".post")];
  function filter() {
    const terms = query.value.trim().toLowerCase().split(/\s+/);
    let n = 0;
    for (const post of posts) {
      const body =
        post.textContent.toLowerCase() + " " + (full[post.pathname] || "");
      post.hidden = !terms.every((term) => body.includes(term));
      if (!post.hidden) n++;
    }
    document.querySelector("#count").textContent = n
      ? n + " post" + (n === 1 ? "" : "s")
      : "No matching posts. Try a different search.";
  }
  query.oninput = filter;
  if (location.search.includes("search")) query.focus();
  fetch("/search.json")
    .then((r) => r.json())
    .then((data) => {
      full = data;
      filter();
    })
    .catch(() => {
      query.placeholder = "Search by title";
      filter();
    });
}
const copy = document.querySelector(".copy-link");
if (copy)
  copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(copy.dataset.link);
      copy.textContent = "Link copied";
    } catch {
      copy.textContent = copy.dataset.link;
    }
  };
for (const image of document.querySelectorAll(".body img")) {
  if (image.closest("a")) continue;
  const link = document.createElement("a");
  link.href = image.src;
  link.target = "_blank";
  link.rel = "noopener";
  image.replaceWith(link);
  link.append(image);
}
