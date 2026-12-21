(() => {
	"use strict";
	const $ = (id) => document.getElementById(id),
		one = (q) => document.querySelector(q);
	const paths = {
		sound: "M3 11v2m4-6v10M11 4v16m4-13v10m4-7v4m3-3v2",
		phones:
			"M3 16v-3a9 9 0 0 1 18 0v3M3 14a2 2 0 0 1 2-2h2v8H5a2 2 0 0 1-2-2zm18 0a2 2 0 0 0-2-2h-2v8h2a2 2 0 0 0 2-2z",
		text: "M3 5h18M3 10h14M3 15h17M3 20h10",
		list: "M8 6h13M8 12h13M8 18h13M3 6h.4M3 12h.4M3 18h.4",
		mark: "M5 5Q5 3 7 3H17Q19 3 19 5V21L12 16 5 21Z",
		save: "M4.5 5Q4.5 3 6.5 3H17.5Q19.5 3 19.5 5V21L12 16 4.5 21ZM12 6.7V13M9 9.8H15",
		sliders:
			"M3 7H7M11 7H21M3 17H13M17 17H21M11 7A2.3 2.3 0 1 1 6.4 7a2.3 2.3 0 1 1 4.6 0M17.6 17a2.3 2.3 0 1 1-4.6 0 2.3 2.3 0 1 1 4.6 0",
		left: "M6 5v14M18.5 5L8 12l10.5 7z",
		right: "M18 5v14M5.5 5L16 12 5.5 19z",
		moon: "M20.8 14A9 9 0 1 1 10 3.2 7.5 7.5 0 0 0 20.8 14Z",
		close: "M6 6l12 12M6 18L18 6",
		go: "M5 12h14M13 6l6 6-6 6",
		down: "M6 9l6 6 6-6",
		feather: "M20.5 3.5c-3-2-6-.5-8.5 2L6 12v6h6l6.5-6.5c2.5-2.5 4-5.8 2-8zM3 21 16 8m-6 6h6",
		next: "m9 6 6 6-6 6",
		tick: "M4 12l5 5L20 6",
		file: "M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4",
		ret: "M3 5v6h6M3 11Q7 4 13 5a8 8 0 1 1-7 12",
	};
	function icon(name, size = 20) {
		const turn = name === "forward" || name === "backward";
		const art = turn
			? '<path d="M12 4a9.3 9.3 0 1 1-6.6 2.7M8 .9l4.1 3.2-4.1 3.4" ' +
				(name === "backward" ? 'transform="translate(24 0) scale(-1 1)"' : "") +
				'/><text x="12" y="16.9" fill="currentColor" stroke="none" text-anchor="middle" font-size="9.2" font-weight="660" font-family="system-ui">15</text>'
			: '<path d="' + paths[name] + '"/>';
		return (
			'<svg aria-hidden="true" width="' +
			size +
			'" height="' +
			size +
			'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">' +
			art +
			"</svg>"
		);
	}
	function button(id, label, body, cls = "") {
		return (
			'<button type="button" id="' +
			id +
			'" aria-label="' +
			label +
			'" title="' +
			label +
			'" class="' +
			cls +
			'">' +
			body +
			"</button>"
		);
	}
	const player = $("player"),
		audio = one("audio"),
		nav = one("nav"),
		pos = $("position"),
		transcript = $("transcript");
	if (
		getComputedStyle(document.documentElement).getPropertyValue("--spoken-stride").trim() !==
			"ready" ||
		!window.speech ||
		!window.drawStride ||
		!window.spokenPreview ||
		!player ||
		!window.HTMLDialogElement ||
		!pos?.max ||
		!document.querySelector(".passage")
	)
		return;
	const data = JSON.parse($("timeline").textContent),
		prefs = window.spokenPreview;
	const body = document.body,
		reduced = matchMedia("(prefers-reduced-motion:reduce)");
	const fmt = (ms) => {
		const n = Math.max(0, Math.floor(ms / 1000));
		return (
			(n >= 3600 ? Math.floor(n / 3600) + ":" : "") +
			String(Math.floor(n / 60) % 60).padStart(n >= 3600 ? 2 : 1, "0") +
			":" +
			String(n % 60).padStart(2, "0")
		);
	};
	const load = (k, d) => {
		try {
			return localStorage.getItem("spoken-motion:" + k) ?? d;
		} catch {
			return d;
		}
	};
	const save = (k, v) => {
		try {
			localStorage.setItem("spoken-motion:" + k, v);
		} catch {}
	};
	const delay = (f, n) => setTimeout(f, n);
	const birds = ["raspberry", "herb", "kumquat"];
	const sceneOptions = [
		["perch", "Perch"],
		["flight", "Flight"],
	];
	const initialUrl = new URL(location.href);
	let art =
		[initialUrl.hash.slice(1), initialUrl.searchParams.get("art"), load("bird"), prefs.art].find(
			(name) => birds.includes(name),
		) ?? birds[0];
	let scene =
		[initialUrl.searchParams.get("scene"), load("scene")].find((value) =>
			sceneOptions.some(([option]) => option === value),
		) ?? sceneOptions[0][0];
	let quiet = load("motion", "on") === "off",
		reading = false,
		dragging = false,
		frame = 0,
		msgTimer = 0;
	const still = () => reduced.matches || quiet;
	const on = (id, f) => $(id).addEventListener("click", f);
	const motion = (node, frames, duration = 380) => {
		if (!still()) return node.animate(frames, { duration, easing: "cubic-bezier(.18,.87,.31,1)" });
	};
	const showTitle = (node, label) => {
		node.setAttribute("aria-label", label);
		node.title = label;
	};
	const name = document.title;
	const entries = [...nav.querySelectorAll("a[data-seek]")];
	const sec = () => entries.findIndex((a) => a.hasAttribute("aria-current"));
	const mediaNames = data.tracks.map((track) => new URL(track.src, location.href).href);
	let track = 0;
	const now = () =>
		audio.ended && track === data.tracks.length - 1
			? data.duration
			: Math.min(
					data.duration,
					(data.tracks[track]?.start_ms || 0) + Math.round(audio.currentTime * 1000),
				);
	const listenIcon = icon("phones", 17),
		readIcon = icon("text", 17);
	const logo =
		'<svg class="logo" width="31" height="30" viewBox="0 0 32 30" aria-hidden="true"><g stroke="currentColor" stroke-width="4" stroke-linecap="round" transform="skewX(-10) translate(3 0)"><path d="M3 13v5"/><path d="M9.5 8v15"/><path d="M16 3v24"/><path d="M22.5 8v15"/><path d="M29 13v5"/></g></svg>';
	body.insertAdjacentHTML(
		"afterbegin",
		'<header class="topbar"><a class="wordmark" href="#stage" aria-label="Spoken, back to player">' +
			logo +
			"Spoken</a>" +
			'<div class="modes" role="group" aria-label="View"><span id="rail"></span>' +
			button("listenTab", "Listen", listenIcon + "<span>Listen</span>") +
			button("readTab", "Read along", readIcon + "<span>Read along</span>") +
			'</div><div class="quick">' +
			button("chapters", "Sections", icon("list", 22)) +
			button("places", "Bookmarks", icon("mark", 21) + "<i hidden></i>") +
			button("settings", "Settings", icon("sliders", 22)) +
			'</div></header><main id="stage">' +
			button(
				"mascot",
				"Read along from the current passage",
				'<canvas id="drawing" width="1200" height="720" aria-hidden="true"></canvas>',
				"cover",
			) +
			'<div id="listenBody"><h1 id="headline"></h1><div class="caption">' +
			button(
				"chapter",
				"Show sections",
				'<span id="chapterNo"></span><span id="sectionName"></span>' + icon("down", 15),
			) +
			'</div><div id="holder"></div><div id="resumeHolder"></div></div></main>' +
			'<div id="bottom"><div class="footLeft">' +
			button(
				"changeArt",
				"Switch bird",
				icon("feather", 18) + '<span id="artName"></span>' + icon("next", 14),
			) +
			'</div><span id="byline"></span>' +
			button("sleep", "Sleep timer", icon("moon", 17) + '<span id="remaining">Sleep timer</span>') +
			"</div>" +
			'<div id="feedback" role="status" hidden></div>' +
			'<dialog id="sheet" aria-labelledby="sheetTitle"><div class="sheetHead"><h2 id="sheetTitle"></h2>' +
			button("closeSheet", "Close", icon("close", 23)) +
			'</div><div id="panels"><div id="contentsPanel"></div><div id="spotsPanel"></div>' +
			'<div id="optionsPanel"><div class="row">Playback speed' +
			button("rateOption", "Playback speed", "<span></span>" + icon("go", 17)) +
			"</div>" +
			'<div class="row">Sleep timer' +
			button("sleepOption", "Sleep timer", "<span></span>" + icon("go", 17)) +
			"</div>" +
			'<div class="row">Text size<div class="fontButtons">' +
			button("smaller", "Decrease text size", "A−") +
			button("bigger", "Increase text size", "A+") +
			"</div></div>" +
			'<label class="row">Follow narration<span id="autoSlot"></span></label>' +
			'<label class="row">Animate artwork<input id="animate" type="checkbox"></label>' +
			'<label class="row">Bird scene<select id="scene"></select></label>' +
			'<label class="row" id="volumeRow">Volume<input id="volume" type="range" min="0" max="1" step="0.01" value="1"></label>' +
			'<div class="files"></div><div id="credit"></div></div><div id="ratesPanel"></div><div id="sleepPanel"></div></div></dialog>',
	);
	$("headline").textContent = name;
	if (prefs.voice) {
		const voiceName = document.createElement("span");
		voiceName.textContent = prefs.voice;
		$("byline").append("AI voice ", voiceName);
		$("credit").textContent = "Synthesized narration · " + prefs.voice;
	}
	const labels = {
		contents: "Sections",
		spots: "Bookmarks",
		options: "Settings",
		rates: "Playback speed",
		sleep: "Sleep timer",
	};
	const sheet = $("sheet");
	$("contentsPanel").append(nav);
	$("spotsPanel").append($("bookmarks"));
	$("autoSlot").append($("follow"));
	$("resumeHolder").append($("resume"));
	const files = one(".files");
	[...one("aside details").querySelectorAll("a")].forEach((a, i) => {
		a.innerHTML =
			icon("file", 17) +
			"<span>Download audio" +
			(data.tracks.length > 1 ? " " + (i + 1) : "") +
			"</span>";
		a.download = data.tracks[i].src.split("/").pop();
		files.append(a);
	});
	for (const id of ["status", "bookmark-status"]) {
		body.append($(id));
	}
	const consoleEl = one(".console");
	const keyControls = ["previous-section", "backward", "forward", "next-section", "save-bookmark"];
	const oldControls = keyControls.map((id) => $(id));
	const speed = $("speed"),
		follow = $("follow"),
		clock = $("clock"),
		current = $("current-section");
	const playIcon =
		'<svg viewBox="0 0 28 28" width="32" height="32" aria-hidden="true"><path fill="currentColor" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" d="M7 4L16 9.2V18.8L7 24Z"/><path fill="currentColor" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" d="M16 9.2L24 13.9V14.1L16 18.8Z"/></svg>';
	const transport = document.createElement("div");
	transport.className = "deck";
	transport.innerHTML =
		button("rate", "Playback speed", "1×") +
		'<div class="cluster">' +
		button("toggle", "Play", playIcon) +
		"</div>";
	const cluster = transport.querySelector(".cluster");
	cluster.prepend(...oldControls.slice(0, 2));
	cluster.append(...oldControls.slice(2, 4));
	transport.append(oldControls[4]);
	["left", "backward", "forward", "right", "save"].forEach((sym, i) => {
		const el = oldControls[i];
		el.innerHTML = icon(sym, [23, 27, 27, 23, 24][i]);
		el.title = el.getAttribute("aria-label") || "Save bookmark";
		if (i === 4) showTitle(el, "Save bookmark");
	});
	const wave = document.createElement("div");
	wave.className = "soundbar";
	wave.innerHTML =
		'<span id="elapsed">0:00</span><div id="scrub"><canvas id="bars" aria-hidden="true"></canvas><span id="thumb"></span><output id="peek" hidden></output></div><span id="duration"></span>';
	wave.querySelector("#scrub").append(pos);
	const followNow = document.createElement("button");
	followNow.type = "button";
	followNow.id = "followNow";
	followNow.hidden = true;
	followNow.setAttribute("aria-controls", "transcript");
	followNow.innerHTML =
		icon("ret", 17) +
		'<span>Follow narration</span><span class="followState" aria-hidden="true"></span>';
	const assist = document.createElement("div");
	assist.className = "assist";
	assist.append(speed, clock, current);
	consoleEl.replaceChildren(audio, assist, followNow, wave, transport);
	$("holder").append(player);
	const chapterBar = document.createElement("div");
	chapterBar.className = "readingHead";
	chapterBar.innerHTML =
		"<span></span>" + button("readSections", "Show sections", icon("list", 19));
	chapterBar.firstElementChild.textContent = name;
	const textWrap = one(".layout");
	textWrap.prepend(chapterBar);
	$("duration").textContent = fmt(data.duration);
	document.documentElement.style.setProperty(
		"--font-size",
		Math.max(17, Math.min(31, +load("font", 22) || 22)) + "px",
	);
	const stepFont = (dir) => {
		let n = Math.min(
			31,
			Math.max(
				17,
				(parseInt(document.documentElement.style.getPropertyValue("--font-size")) || 22) + dir,
			),
		);
		document.documentElement.style.setProperty("--font-size", n + "px");
		save("font", n);
		// Resizing the text can move the scroll anchor even while paused.
		if (reading && follow.checked) follow.dispatchEvent(new Event("change"));
		$("smaller").disabled = n <= 17;
		$("bigger").disabled = n >= 31;
	};
	stepFont(0);
	on("smaller", () => stepFont(-2));
	on("bigger", () => stepFont(2));
	function announce(message) {
		const toast = $("feedback");
		clearTimeout(msgTimer);
		toast.textContent = message;
		toast.hidden = false;
		motion(
			toast,
			[
				{ opacity: 0, translate: "0 9px" },
				{ opacity: 1, translate: "0 0" },
			],
			200,
		);
		msgTimer = delay(() => {
			toast.hidden = true;
		}, 3000);
	}
	let closing;
	function openPanel(panel, opener) {
		if (closing) {
			closing.onfinish = null;
			closing.cancel();
			closing = null;
		}
		$("sheetTitle").textContent = labels[panel];
		for (const node of $("panels").children) node.hidden = node.id !== panel + "Panel";
		if (!sheet.open) {
			// WebKit does not focus buttons on pointer clicks. Give the dialog a return target.
			$(opener).focus({ preventScroll: true });
			sheet.showModal();
			motion(
				sheet,
				[
					{ transform: "translateY(25px) scale(.97)", opacity: 0.1 },
					{ transform: "none", opacity: 1 },
				],
				330,
			);
		}
		motion(
			$(panel + "Panel"),
			[
				{ opacity: 0, transform: "translateX(10px)" },
				{ opacity: 1, transform: "none" },
			],
			240,
		);
		$("closeSheet").focus({ preventScroll: true });
	}
	function dismiss() {
		if (!sheet.open || closing) return;
		const done = () => {
			sheet.close();
			closing = null;
		};
		closing = motion(
			sheet,
			[
				{ opacity: 1, transform: "none" },
				{ opacity: 0, transform: "translateY(10px) scale(.985)" },
			],
			130,
		);
		if (closing) closing.onfinish = done;
		else done();
	}
	on("closeSheet", dismiss);
	sheet.addEventListener("cancel", (ev) => {
		ev.preventDefault();
		dismiss();
	});
	sheet.addEventListener("click", (ev) => {
		const r = sheet.getBoundingClientRect();
		if (
			ev.target === sheet &&
			(ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom)
		)
			dismiss();
	});
	for (const id of ["chapters", "chapter", "readSections"]) on(id, () => openPanel("contents", id));
	on("places", () => openPanel("spots", "places"));
	on("settings", () => openPanel("options", "settings"));
	for (const id of ["rate", "rateOption"]) on(id, () => openPanel("rates", id));
	for (const id of ["sleep", "sleepOption"]) on(id, () => openPanel("sleep", id));
	$("volume").addEventListener("input", (ev) => {
		audio.volume = +ev.target.value;
	});
	audio.addEventListener("volumechange", () => {
		$("volume").value = audio.volume;
	});
	if (/iPhone|iPad|iPod/.test(navigator.userAgent)) $("volumeRow").hidden = true;
	function choice(parent, text, choose) {
		const el = document.createElement("button");
		el.innerHTML = "<span></span>" + icon("tick", 18);
		el.firstChild.textContent = text;
		el.addEventListener("click", () => {
			choose();
			dismiss();
		});
		$(parent).append(el);
		return el;
	}
	const rates = [0.75, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2];
	speed.replaceChildren();
	const rateButtons = rates.map((n) => {
		const option = new Option(n + "×", String(n));
		speed.add(option);
		return choice("ratesPanel", n === 1 ? "1× · Normal" : n + "×", () => {
			speed.value = String(n);
			speed.dispatchEvent(new Event("change"));
			save("speed", n);
			markSpeed();
		});
	});
	function markSpeed() {
		const label = speed.value + "×";
		$("rate").textContent = label;
		showTitle($("rate"), "Playback speed " + label);
		showTitle($("rateOption"), "Playback speed " + label);
		one("#rateOption span").textContent = label;
		rateButtons.forEach((b, i) => b.setAttribute("aria-pressed", rates[i] === +speed.value));
	}
	speed.value = String(rates.includes(+load("speed", 1)) ? +load("speed", 1) : 1);
	audio.defaultPlaybackRate = audio.playbackRate = +speed.value;
	markSpeed();
	let deadline = 0,
		timer = 0,
		endSection = false,
		until = 0;
	const timers = [0, 5, 10, 15, 30, 45, 60, -1],
		timerButtons = timers.map((n) =>
			choice("sleepPanel", n === 0 ? "Off" : n === -1 ? "End of section" : n + " minutes", () =>
				setTimer(n),
			),
		);
	function setTimer(n) {
		clearInterval(timer);
		deadline = n > 0 ? Date.now() + n * 60000 : 0;
		endSection = n === -1;
		until = endSection ? Number(entries[sec() + 1]?.dataset.seek) || data.duration : 0;
		timerButtons.forEach((el, i) => el.setAttribute("aria-pressed", timers[i] === n));
		if (deadline) timer = setInterval(checkSleep, 500);
		checkSleep();
		$("sleep").classList.toggle("set", !!n);
	}
	function checkSleep() {
		if ((deadline && Date.now() >= deadline) || (endSection && now() >= until - 2)) {
			player.dispatchEvent(new Event("spoken-sleep"));
			setTimer(0);
			announce("Sleep timer ended");
			return;
		}
		const value = deadline ? fmt(deadline - Date.now()) : endSection ? "End of section" : "";
		$("remaining").textContent = value || "Sleep timer";
		showTitle($("sleep"), value ? "Sleep timer " + value : "Sleep timer");
		showTitle($("sleepOption"), "Sleep timer " + (value || "Off"));
		one("#sleepOption span").textContent = value || "Off";
	}
	setTimer(0);
	audio.addEventListener("timeupdate", checkSleep);
	document.addEventListener("visibilitychange", checkSleep);
	const snap = () => {
		if (reading && follow.checked) follow.dispatchEvent(new Event("change"));
	};
	function pickSection(a, untimed) {
		const section = $(a.hash.slice(1));
		if (!section) return;
		if (untimed) {
			follow.checked = false;
			switchMode(true);
			refreshFollow();
		}
		if (reading)
			sheet.addEventListener(
				"close",
				() => {
					section.focus({ preventScroll: true });
					if (untimed || !follow.checked)
						section.scrollIntoView({ block: "start", behavior: "instant" });
					else snap();
				},
				{ once: true },
			);
		dismiss();
	}
	nav.querySelectorAll("a:not([data-seek])").forEach((a) =>
		a.addEventListener("click", (ev) => {
			if (ev.altKey || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
			ev.preventDefault();
			pickSection(a, true);
		}),
	);
	function refreshFollow() {
		followNow.setAttribute("aria-pressed", follow.checked);
		followNow.lastElementChild.textContent = follow.checked ? "On" : "Off";
	}
	follow.addEventListener("change", refreshFollow);
	transcript.addEventListener("toggle", (event) => {
		if (event.target.matches("details.references[open]") && follow.checked) {
			follow.checked = false;
			follow.dispatchEvent(new Event("change"));
		}
	}, true);
	on("followNow", () => {
		follow.checked = !follow.checked;
		follow.dispatchEvent(new Event("change"));
	});
	function switchMode(toRead) {
		if (reading === toRead) return;
		reading = toRead;
		if (reading) {
			body.append(player);
			textWrap.hidden = false;
		} else {
			$("holder").append(player);
			textWrap.hidden = true;
			// The previous passage no longer expresses the listener's location.
			// Keep preview parameters and unrelated fragments such as #herb.
			if (transcript.contains($(location.hash.slice(1)))) {
				try {
					history.replaceState(history.state, "", location.href.split("#")[0]);
				} catch {
					location.hash = "";
				}
			}
		}
		body.classList.toggle("reading", reading);
		$("stage").hidden = reading;
		followNow.hidden = !reading;
		document.documentElement.style.setProperty(
			"--player-clearance",
			player.offsetHeight + 12 + "px",
		);
		$("listenTab").setAttribute("aria-pressed", !reading);
		$("readTab").setAttribute("aria-pressed", reading);
		if (reading) snap();
		else window.scrollTo({ top: 0, behavior: "instant" });
		refreshFollow();
		refreshRail();
		fit();
		motion(
			reading ? transcript : $("stage"),
			[
				{ opacity: 0.18, transform: "translateY(12px)" },
				{ opacity: 1, transform: "none" },
			],
			330,
		);
		motion(
			player,
			[
				{ opacity: 0.4, transform: "translateY(7px)" },
				{ opacity: 1, transform: "none" },
			],
			280,
		);
	}
	function refreshRail() {
		const tab = $(reading ? "readTab" : "listenTab"),
			rail = $("rail");
		rail.style.width = tab.offsetWidth + "px";
		rail.style.transform = "translateX(" + tab.offsetLeft + "px)";
	}
	on("readTab", () => switchMode(true));
	on("listenTab", () => switchMode(false));
	on("mascot", () => {
		follow.checked = true;
		switchMode(true);
		const passage = transcript.querySelector('.passage[aria-current="true"]') ?? transcript;
		passage.tabIndex = -1;
		passage.focus({ preventScroll: true });
	});
	one(".wordmark").addEventListener("click", (ev) => {
		ev.preventDefault();
		switchMode(false);
		window.scrollTo({ top: 0, behavior: "instant" });
	});
	entries.forEach((a, i) => {
		const stamp = document.createElement("span");
		stamp.textContent = fmt(+a.dataset.seek);
		stamp.className = "when";
		a.append(stamp);
		a.addEventListener("click", (ev) => {
			if (!ev.altKey && !ev.ctrlKey && !ev.metaKey && !ev.shiftKey) {
				pickSection(a, false);
			}
		});
	});
	$("bookmark-list").addEventListener("click", (e) => {
		if (e.target.closest("button:first-child")) {
			dismiss();
			requestAnimationFrame(snap);
		}
	});
	function onChange(el, fn) {
		new MutationObserver(fn).observe(el, { childList: true, subtree: true, characterData: true });
		fn();
	}
	function updateSection() {
		$("chapterNo").textContent =
			sec() >= 0 && entries.length > 1 ? sec() + 1 + " / " + entries.length : "";
		$("sectionName").textContent = current.textContent || "Sections";
		showTitle(
			$("chapter"),
			["Show sections", $("chapterNo").textContent, $("sectionName").textContent]
				.filter(Boolean)
				.join(", "),
		);
		motion(
			$("sectionName"),
			[
				{ opacity: 0.2, transform: "translateY(6px)" },
				{ opacity: 1, transform: "none" },
			],
			260,
		);
	}
	onChange(current, updateSection);
	onChange($("bookmark-list"), () => {
		one("#places i").hidden = !$("bookmark-list").children.length;
	});
	onChange($("bookmark-status"), () => {
		const message = $("bookmark-status").textContent;
		if (message) announce(message);
	});
	onChange($("status"), () => {
		const message = $("status").textContent;
		if (message && !message.startsWith("Seeking")) announce(message);
	});
	function updateResume() {
		const resume = $("resume");
		const parts = resume.textContent.split(" ");
		if (!resume.hidden && parts.length > 1)
			resume.textContent = "Resume at " + parts.at(-1).replace(/^0:0?/, "");
	}
	updateResume();
	for (const p of transcript.querySelectorAll(".passage")) {
		const act = p.querySelector(".passage-actions");
		if (!act) continue;
		const buttons = act.querySelectorAll("button");
		const text = p.querySelector(".prose");
		buttons[0].textContent = "Seek";
		buttons[1].innerHTML = icon("phones", 15) + "Listen from here";
		text.addEventListener("click", () => {
			if (!getSelection()?.toString()) buttons[0].click();
		});
	}

	const draw = $("drawing"),
		ctx = draw.getContext("2d"),
		bars = $("bars"),
		pen = bars.getContext("2d");
	const waveData = window.speech;
	let w = 0,
		h = 0,
		last = 0,
		jumped = -5000,
		kicked = -5000,
		artTime = 0,
		runTime = 0,
		playerInView = true,
		inkInView = true;
	let hover = -1,
		hoverEnd = -1,
		hoverAmp = 0,
		playing = false,
		energy = 0,
		run = 0,
		playMorph = 0;
	const pathsPlay = $("toggle").querySelectorAll("path");
	const mix = (a, b, s) => a + (b - a) * s;
	function playShape(q) {
		const left = [7, 4, 16, 9.2, 16, 18.8, 7, 24],
			right = [16, 9.2, 24, 13.9, 24, 14.1, 16, 18.8];
		for (const [i, arr] of [left, right].entries()) {
			const end = i ? [17, 5, 21, 5, 21, 23, 17, 23] : [7, 5, 11, 5, 11, 23, 7, 23];
			pathsPlay[i].setAttribute(
				"d",
				"M" + arr.map((x, j) => mix(x, end[j], q).toFixed(2)).join(" ") + "Z",
			);
		}
	}
	function redraw() {
		if (!frame && !document.hidden) frame = requestAnimationFrame(paint);
	}
	function fit() {
		const ratio = Math.min(3, Math.max(2, devicePixelRatio || 1));
		const dw = draw.clientWidth;
		if (dw > 0) {
			draw.width = Math.round(dw * ratio);
			draw.height = Math.round(dw * 0.6 * ratio);
			ctx.setTransform(draw.width / 600, 0, 0, draw.height / 360, 0, 0);
		}
		w = bars.clientWidth;
		h = bars.clientHeight;
		if (w > 0 && h > 0) {
			bars.width = Math.round(w * ratio);
			bars.height = Math.round(h * ratio);
			pen.setTransform(bars.width / w, 0, 0, bars.height / h, 0, 0);
		}
		refreshRail();
		redraw();
	}
	function paintWave(fraction, active) {
		if (!w || !h) return;
		const nb = Math.min(160, Math.floor(w / 4.1)),
			pitch = w / nb,
			thick = Math.min(3, pitch * 0.57);
		pen.clearRect(0, 0, w, h);
		pen.lineCap = "round";
		pen.lineWidth = thick;
		function height(i) {
			const n = Math.floor(((i + 0.5) * 160) / nb),
				a = waveData.bars[n] || 0;
			const x = (i + 0.5) / nb;
			const hot = hoverAmp * Math.exp(-Math.pow(((x - hoverEnd) * w) / 18, 2));
			const head = active ? Math.exp(-Math.pow(((x - fraction) * w) / 12, 2)) : 0;
			return Math.min(h * 0.46, 1 + a * a * h * 0.31 + hot * h * 0.14 + head * energy * h * 0.14);
		}
		for (let i = 0; i < nb; i++) {
			const x = (i + 0.5) * pitch,
				amp = height(i);
			pen.strokeStyle = x <= fraction * w ? "#11110f" : "#8b8b87";
			pen.beginPath();
			pen.moveTo(x, h * 0.5 - amp);
			pen.lineTo(x, h * 0.5 + amp);
			pen.stroke();
		}
		$("thumb").style.transform = "translate3d(" + fraction * w + "px,0,0)";
	}
	let lastElapsed = -1;
	function paint(time) {
		frame = 0;
		if (document.hidden || (!inkInView && !playerInView)) return;
		const dt = Math.min(0.05, (time - last) * 0.001 || 0.016);
		last = time;
		const frozen = still(),
			active = playing && !frozen,
			ms = dragging ? +pos.value : now();
		if (lastElapsed !== Math.floor(ms / 1000)) {
			$("elapsed").textContent = fmt(ms);
			lastElapsed = Math.floor(ms / 1000);
		}
		const index = ms * 0.001 * waveData.rate,
			base = Math.floor(index);
		const amp = mix(waveData.samples[base] || 0, waveData.samples[base + 1] || 0, index - base);
		const lastMotion = playMorph;
		playMorph = frozen ? +playing : mix(playMorph, +playing, 1 - Math.exp(-dt * 21));
		if (Math.abs(playMorph - +playing) < 0.002) playMorph = +playing;
		if (lastMotion !== playMorph) playShape(playMorph);
		const ease = 1 - Math.exp(-dt * 13);
		hoverAmp = frozen ? 0 : mix(hoverAmp, +(hover >= 0), ease);
		if (hover >= 0) hoverEnd = hoverEnd < 0 ? hover : mix(hoverEnd, hover, ease * 1.4);
		if (hoverAmp < 0.001 && hover < 0) {
			hoverAmp = 0;
			hoverEnd = -1;
		}
		energy = mix(energy, active ? amp : 0, 1 - Math.exp(-dt * 17));
		run = mix(run, +active, ease);
		const p = Math.min(1, Math.max(0, ms / data.duration));
		const jump = frozen ? 0 : Math.sin(Math.PI * Math.min(1, (time - jumped) / 600));
		const kick = frozen ? 0 : Math.max(0, 1 - (time - kicked) / 510) ** 2;
		if (playerInView) paintWave(p, active);
		if (inkInView && !reading) {
			if (!frozen) {
				artTime += dt * run;
				runTime += dt * run * (1.12 + energy * 0.32);
			}
			const s = {
				t: frozen ? 0 : artTime,
				energy,
				progress: p,
				playing,
				kick,
				reduced: frozen,
				jump,
				stride: frozen ? 0 : runTime,
				bird: art,
				scene,
				run: frozen ? 0 : run,
			};
			ctx.clearRect(0, 0, 600, 360);
			window.drawStride(ctx, s);
		}
		if (
			!frozen &&
			(active ||
				jump > 0.0001 ||
				time - jumped < 600 ||
				kick > 0.0001 ||
				run > 0.001 ||
				playMorph !== +playing ||
				Math.abs(hoverAmp - +(hover >= 0)) > 0.001 ||
				(hover >= 0 && Math.abs(hoverEnd - hover) > 0.001))
		)
			redraw();
	}
	const nextBird = () => birds[(birds.indexOf(art) + 1) % birds.length];
	const birdName = (bird) => bird[0].toUpperCase() + bird.slice(1);
	function labelArt() {
		const current = birdName(art);
		$("artName").textContent = current;
		showTitle($("changeArt"), current + ". Switch bird to " + birdName(nextBird()));
		showTitle($("mascot"), current + ". Read along from the current passage");
	}
	function changeArt() {
		art = nextBird();
		labelArt();
		// Only a deliberate switch should override a future article’s starting bird.
		save("bird", art);
		const url = new URL(location.href);
		if (birds.includes(url.hash.slice(1))) url.hash = art;
		if (url.searchParams.has("art")) url.searchParams.set("art", art);
		try {
			history.replaceState(null, "", url);
		} catch {
			if (url.searchParams.has("art")) location.hash = art;
		}
		kicked = performance.now();
		redraw();
		motion(
			draw,
			[
				{ opacity: 0.05, transform: "scale(.92) translateY(10px)" },
				{ opacity: 1, transform: "none" },
			],
			460,
		);
	}
	on("changeArt", changeArt);
	const sceneSelect = $("scene");
	for (const [value, label] of sceneOptions) sceneSelect.add(new Option(label, value));
	sceneSelect.value = scene;
	sceneSelect.addEventListener("change", () => {
		scene = sceneSelect.value;
		save("scene", scene);
		const url = new URL(location.href);
		if (url.searchParams.has("scene")) {
			url.searchParams.delete("scene");
			try {
				history.replaceState(history.state, "", url);
			} catch {
				// A local file may disallow changing its query without reloading.
			}
		}
		redraw();
	});
	function reflectMotion() {
		$("animate").checked = !still();
		$("animate").disabled = reduced.matches;
		body.classList.toggle("still", still());
		redraw();
	}
	$("animate").addEventListener("change", () => {
		quiet = !$("animate").checked;
		save("motion", quiet ? "off" : "on");
		reflectMotion();
	});
	reduced.addEventListener("change", reflectMotion);
	function cue() {
		kicked = performance.now();
		redraw();
	}
	function leap() {
		jumped = performance.now();
		cue();
	}
	function reflect() {
		playing = !audio.paused && !audio.ended;
		body.classList.toggle("playing", playing);
		showTitle($("toggle"), playing ? "Pause" : audio.ended ? "Replay" : "Play");
		redraw();
	}
	function toggle() {
		if (!audio.paused) {
			audio.pause();
			return;
		}
		if (audio.ended && track === data.tracks.length - 1) {
			$("restartOrigin").click();
			return;
		}
		audio.play().catch(() => announce("Could not play. Open Settings to download the audio."));
	}
	on("toggle", toggle);
	function syncTrack() {
		const i = mediaNames.indexOf(audio.currentSrc || audio.src);
		if (i >= 0) track = i;
		redraw();
	}
	["loadedmetadata", "durationchange", "emptied"].forEach((k) =>
		audio.addEventListener(k, syncTrack),
	);
	for (const event of ["play", "pause", "ended", "error", "playing"])
		audio.addEventListener(event, reflect);
	audio.addEventListener("timeupdate", redraw);
	audio.addEventListener("seeked", cue);
	on("save-bookmark", () => {
		if (!/saved/i.test($("bookmark-status").textContent)) return;
		leap();
		const b = $("save-bookmark"),
			mark = one("#places svg");
		b.classList.add("confirmed");
		clearTimeout(b.clear);
		b.clear = delay(() => b.classList.remove("confirmed"), 1050);
		if (!still()) {
			const arc = document.createElement("i");
			arc.className = "flyingMark";
			arc.innerHTML = icon("mark", 22);
			body.append(arc);
			const a = b.getBoundingClientRect(),
				z = mark.getBoundingClientRect();
			const dx = z.x - a.x + z.width / 2 - a.width / 2,
				dy = z.y - a.y + z.height / 2 - a.height / 2;
			arc.style.left = a.x + a.width / 2 - 11 + "px";
			arc.style.top = a.y + a.height / 2 - 11 + "px";
			const travel = arc.animate(
				[
					{ transform: "scale(.82)", opacity: 0.1 },
					{
						transform:
							"translate(" + dx * 0.18 + "px," + (dy * 0.45 - 35) + "px) rotate(-24deg) scale(1.2)",
						opacity: 1,
						offset: 0.38,
					},
					{
						transform: "translate(" + dx + "px," + dy + "px) rotate(6deg) scale(.75)",
						opacity: 0.92,
					},
				],
				{ duration: 460, easing: "cubic-bezier(.3,.51,.43,1)" },
			);
			travel.onfinish = travel.oncancel = () => arc.remove();
		}
		motion(
			mark,
			[
				{ transform: "rotate(-14deg) scale(.7)" },
				{ transform: "rotate(6deg) scale(1.25)" },
				{ transform: "none" },
			],
			490,
		);
	});
	for (const id of ["forward", "backward", "next-section", "previous-section"]) {
		on(id, () => {
			const rot = id === "forward" ? 34 : id === "backward" ? -34 : 0;
			const push = id === "next-section" ? 6 : id === "previous-section" ? -6 : 0;
			motion(
				$(id).firstElementChild,
				[
					{ transform: "none" },
					{ transform: "translateX(" + push + "px) rotate(" + rot + "deg)" },
					{ transform: "none" },
				],
				310,
			);
			cue();
		});
	}
	function preview(v) {
		hover = Math.max(0, Math.min(1, v));
		$("peek").textContent = fmt(data.duration * hover);
		$("peek").hidden = false;
		$("peek").style.left = Math.max(21, Math.min(w - 21, hover * w)) + "px";
		redraw();
	}
	function clearPreview() {
		if (dragging) return;
		hover = -1;
		$("peek").hidden = true;
		redraw();
	}
	pos.addEventListener("pointermove", (e) => {
		if (!dragging) preview((e.clientX - pos.getBoundingClientRect().left) / pos.offsetWidth);
	});
	pos.addEventListener("input", () => {
		dragging = true;
		preview(+pos.value / data.duration);
	});
	for (const event of ["change", "pointercancel", "blur"])
		pos.addEventListener(event, () => {
			dragging = false;
			clearPreview();
		});
	pos.addEventListener("pointerleave", clearPreview);
	const bookEnd = () => {
		if (audio.ended && track === data.tracks.length - 1) setTimer(0);
	};
	audio.addEventListener("ended", bookEnd);
	document.addEventListener("visibilitychange", () => {
		if (!document.hidden) {
			syncTrack();
			reflect();
			if (reading && follow.checked) snap();
		}
	});
	const observer = new IntersectionObserver((items) => {
		for (const item of items) {
			if (item.target === draw) inkInView = item.isIntersecting;
			else playerInView = item.isIntersecting;
		}
		redraw();
	});
	observer.observe(draw);
	observer.observe(bars);
	document.addEventListener("keydown", (e) => {
		if (
			e.defaultPrevented ||
			e.altKey ||
			e.metaKey ||
			e.ctrlKey ||
			sheet.open ||
			e.target.closest("input,select,button,a,summary,textarea,[contenteditable]")
		)
			return;
		if (e.code === "Space") {
			e.preventDefault();
			if (!e.repeat) toggle();
		}
		if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
			e.preventDefault();
			$(e.key === "ArrowRight" ? "forward" : "backward").click();
		}
	});
	const watch = new ResizeObserver(fit);
	watch.observe(draw);
	watch.observe(bars);
	watch.observe(one(".modes"));
	$("listenTab").setAttribute("aria-pressed", "true");
	$("readTab").setAttribute("aria-pressed", "false");
	labelArt();
	textWrap.hidden = true;
	body.classList.add("motion");
	const skip = one(".skip");
	body.prepend(skip);
	skip.addEventListener("click", (ev) => {
		ev.preventDefault();
		follow.checked = false;
		switchMode(true);
		refreshFollow();
		transcript.focus({ preventScroll: true });
		transcript.scrollIntoView({ block: "start", behavior: "instant" });
	});
	// A modified click in Sections may open a fresh page at a text fragment.
	// Reveal that target without playing, seeking or overriding the chosen bird.
	function readFragment() {
		const destination = $(location.hash.slice(1));
		if (
			!destination ||
			!transcript.contains(destination) ||
			!destination.matches("section, .passage, #transcript")
		)
			return;
		follow.checked = false;
		switchMode(true);
		refreshFollow();
		destination.tabIndex = -1;
		destination.focus({ preventScroll: true });
		destination.scrollIntoView({ block: "start", behavior: "instant" });
	}
	window.addEventListener("hashchange", readFragment);
	readFragment();
	window.addEventListener("resize", fit);
	fit();
	refreshFollow();
	reflectMotion();
	reflect();
	syncTrack();
	document.fonts.ready.then(fit);
})();
