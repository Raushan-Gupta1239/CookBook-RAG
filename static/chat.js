"use strict";
const form = document.getElementById("chat-form");
const question = document.getElementById("question");
const send = document.getElementById("send");
const messages = document.getElementById("messages");
const csrf = document.querySelector('meta[name="csrf-token"]').content;

function node(tag, text, className = "") {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
}
function bubble(text, className) {
  const el = node("article", text, "bubble " + className);
  messages.append(el);
  return el;
}
function showRecipe(parent, recipe) {
  const card = node("section", "", "recipe");
  card.append(node("h3", recipe.title),
    node("p", "Ingredients: " + recipe.ingredients),
    node("p", recipe.steps, "steps"));
  if (recipe.minutes) card.append(node("p", "Time: " + recipe.minutes + " minutes"));
  if (recipe.source_url && /^https:\/\//i.test(recipe.source_url)) {
    const link = node("a", recipe.source);
    link.href = recipe.source_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    card.append(link);
  } else {
    card.append(node("small", recipe.source, "muted"));
  }
  parent.append(card);
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = question.value.trim();
  if (!query || send.disabled) return;
  bubble(query, "user");
  const response = bubble("Searching the cookbook…", "assistant");
  send.disabled = true;
  question.value = "";
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
      body: JSON.stringify({question: query})
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Search failed.");
    response.textContent = data.answer;
    data.recipes.forEach(recipe => showRecipe(response, recipe));
  } catch (error) {
    response.textContent = error.message || "Could not reach the server.";
    response.classList.add("error");
  } finally {
    send.disabled = false;
    response.scrollIntoView({behavior: "smooth", block: "nearest"});
    question.focus({preventScroll: true});
  }
});
document.querySelectorAll(".suggestion").forEach((button) =>
  button.addEventListener("click", () => {
    question.value = button.dataset.question;
    form.requestSubmit();
  })
);
