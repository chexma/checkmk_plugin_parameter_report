// Behaviour of the Check Parameter Report pages, served by parameter_report_js.py.
//
// No inline JavaScript in the pages: Checkmk 3.0 refuses inline event handlers
// and its target Content-Security-Policy allows scripts from the site only.
// The pages mark elements with classes and data attributes; this file wires them.
(function () {
  "use strict";

  // Forms with a hidden field _pr_confirm ask before they are sent.
  function confirmForms() {
    document.querySelectorAll('input[name="_pr_confirm"]').forEach(function (field) {
      var form = field.form;
      if (!form) { return; }
      form.addEventListener("submit", function (event) {
        if (!window.confirm(field.value)) { event.preventDefault(); }
      });
    });
  }

  // A click on a report's title unfolds the details of its row.
  function detailToggles() {
    document.querySelectorAll("a.pr_toggle").forEach(function (link) {
      link.addEventListener("click", function (event) {
        event.preventDefault();
        var row = link.closest(".pr_row");
        link.setAttribute("aria-expanded", String(row.classList.toggle("pr_open")));
      });
    });
  }

  // A select with data-pr-href opens that URL with the chosen value appended.
  function navigatingSelects() {
    document.querySelectorAll("select[data-pr-href]").forEach(function (select) {
      select.addEventListener("change", function () {
        window.location.href = select.dataset.prHref + encodeURIComponent(select.value);
      });
    });
  }

  // One More menu (details.pr_more) open at a time; a click elsewhere or Escape
  // closes it. The menu takes the page background (the themes have no CSS
  // variable for it).
  function moreMenus() {
    var background = getComputedStyle(document.body).backgroundColor;
    document.querySelectorAll(".pr_list").forEach(function (table) {
      table.style.setProperty("--pr-surface", background);
    });
    document.addEventListener("click", function (event) {
      document.querySelectorAll("details.pr_more[open]").forEach(function (menu) {
        if (!menu.contains(event.target)) { menu.open = false; }
      });
    });
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") { return; }
      document.querySelectorAll("details.pr_more[open]").forEach(function (menu) {
        menu.open = false;
      });
    });
  }

  // While a report runs (#pr_poll with data-active="true"), poll its status
  // every 3 seconds and reload the page when it has finished.
  function pollStatus() {
    var marker = document.getElementById("pr_poll");
    if (!marker || marker.dataset.active !== "true") { return; }
    function poll() {
      fetch("ajax_parameter_report_status.py", {credentials: "same-origin"})
        .then(function (response) { return response.json(); })
        .then(function (data) {
          var s = data.result;
          if (!s || typeof s !== "object") { setTimeout(poll, 3000); return; }
          document.getElementById("pr_title").textContent = s.title;
          document.getElementById("pr_progress").textContent = s.progress;
          document.getElementById("pr_bar").style.width = (s.percent || 0) + "%";
          document.getElementById("pr_track").style.display = s.percent === null ? "none" : "";
          if (!s.active) { window.location.href = "parameter_report.py"; return; }
          setTimeout(poll, 3000);
        })
        .catch(function () { setTimeout(poll, 3000); });
    }
    setTimeout(poll, 3000);
  }

  confirmForms();
  detailToggles();
  navigatingSelects();
  moreMenus();
  pollStatus();
})();
