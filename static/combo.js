// Combo field: a text input plus an arrow that opens its existing
// choices. Add data-combo="<noun>" to an <input list="..."> whose
// <datalist> holds the choices; the noun labels the "New <noun>" row.
// Typing filters; a name not in the list is still submitted as typed.
// Without JavaScript the input keeps its native datalist type-ahead.
(function () {
	document.querySelectorAll("input[data-combo]").forEach(function (input) {
		var source = document.getElementById(input.getAttribute("list"));
		if (!source) {
			return;
		}
		var choices = Array.prototype.map.call(source.options, function (opt) {
			return opt.value;
		});
		var noun = input.getAttribute("data-combo");
		input.removeAttribute("list");

		var wrap = document.createElement("div");
		wrap.className = "combo";
		input.parentNode.insertBefore(wrap, input);
		wrap.appendChild(input);

		var arrow = document.createElement("button");
		arrow.type = "button";
		arrow.className = "combo-arrow";
		arrow.tabIndex = -1;
		arrow.setAttribute("aria-label", "Show all");
		wrap.appendChild(arrow);

		var list = document.createElement("div");
		list.className = "combo-list";
		list.setAttribute("role", "listbox");
		wrap.appendChild(list);

		var rows = [];
		var active = -1;

		function render(showAll) {
			var text = input.value.trim();
			var needle = showAll ? "" : text.toLowerCase();
			list.textContent = "";
			rows = [];
			choices.forEach(function (name) {
				var at = needle ? name.toLowerCase().indexOf(needle) : 0;
				if (at < 0) {
					return;
				}
				var row = document.createElement("div");
				row.className = "combo-row";
				if (needle) {
					var mark = document.createElement("u");
					mark.textContent = name.substr(at, needle.length);
					row.appendChild(document.createTextNode(name.substr(0, at)));
					row.appendChild(mark);
					row.appendChild(document.createTextNode(name.substr(at + needle.length)));
				} else {
					row.textContent = name;
				}
				row.dataset.value = name;
				list.appendChild(row);
				rows.push(row);
			});
			if (text && !showAll && rows.length === 0) {
				var row = document.createElement("div");
				row.className = "combo-row combo-new";
				row.textContent = "New " + noun + ": “" + text + "”";
				row.dataset.value = text;
				list.appendChild(row);
				rows.push(row);
			}
			active = -1;
			wrap.classList.toggle("open", rows.length > 0);
		}

		function close() {
			wrap.classList.remove("open");
			active = -1;
		}

		function highlight(i) {
			if (active >= 0 && rows[active]) {
				rows[active].classList.remove("active");
			}
			active = i;
			if (active >= 0) {
				rows[active].classList.add("active");
				rows[active].scrollIntoView({ block: "nearest" });
			}
		}

		function pick(row) {
			input.value = row.dataset.value;
			close();
		}

		input.addEventListener("focus", function () {
			if (!input.value) {
				render(true);
			}
		});
		input.addEventListener("click", function () {
			if (!wrap.classList.contains("open")) {
				render(!input.value);
			}
		});
		input.addEventListener("input", function () {
			render(false);
		});
		input.addEventListener("keydown", function (e) {
			var isOpen = wrap.classList.contains("open");
			if (e.key === "ArrowDown") {
				e.preventDefault();
				if (!isOpen) {
					render(!input.value);
				} else if (rows.length) {
					highlight(Math.min(active + 1, rows.length - 1));
				}
			} else if (e.key === "ArrowUp" && isOpen) {
				e.preventDefault();
				highlight(Math.max(active - 1, 0));
			} else if (e.key === "Enter" && isOpen && active >= 0) {
				e.preventDefault();
				pick(rows[active]);
			} else if (e.key === "Escape" && isOpen) {
				e.preventDefault();
				close();
			} else if (e.key === "Tab") {
				close();
			}
		});

		arrow.addEventListener("mousedown", function (e) {
			e.preventDefault();
		});
		arrow.addEventListener("click", function () {
			if (wrap.classList.contains("open")) {
				close();
			} else {
				render(true);
			}
			input.focus();
		});

		list.addEventListener("mousedown", function (e) {
			e.preventDefault();
		});
		list.addEventListener("click", function (e) {
			var row = e.target.closest(".combo-row");
			if (row) {
				pick(row);
			}
		});

		document.addEventListener("click", function (e) {
			if (!wrap.contains(e.target)) {
				close();
			}
		});
	});
})();
