"use strict";

(() => {
	const byId = (id) => document.getElementById(id);
	const data = JSON.parse(byId("timeline").textContent);
	const audio = document.querySelector("audio");
	const player = byId("player");
	const position = byId("position");
	const speed = byId("speed");
	const follow = byId("follow");
	const resume = byId("resume");
	const status = byId("status");
	const audioFiles = () =>
		document.body.classList.contains("motion")
			? "download the audio from Settings"
			: "open an audio file";
	const key = "synchronized-reader:v1:" + data.key;
	const bookmarkKey = "spoken:bookmarks:v1:" + data.key + ":";
	const bookTitle = document.title;
	const mediaSession = navigator.mediaSession;
	const currentSection = byId("current-section");
	const previousSection = byId("previous-section");
	const nextSection = byId("next-section");
	const saveBookmark = byId("save-bookmark");
	const bookmarkStatus = byId("bookmark-status");
	const bookmarkList = byId("bookmark-list");
	const sections = Array.from(document.querySelectorAll("nav a[data-seek]"), (link) => ({
		link,
		time: Number(link.dataset.seek),
		title: link.textContent.trim(),
	}))
		.filter(({ time }) => Number.isInteger(time) && time >= 0 && time < data.duration)
		.sort((first, second) => first.time - second.time);
	const skipMs = 15000;
	let sectionIndex = null;
	let bookmarks = [];
	let bookmarkStorage = true;
	let trackIndex = 0;
	let pending = null;
	let revision = 0;
	let engaged = false;
	let active = null;
	let lastScroll = window.scrollY;
	let savedTime = -1;
	let scrubbing = false;
	// A browser may settle a seek at a nearby supported media position.
	const seekTolerance = 0.0021;
	const seekTimeout = 15000;

	// Find the last start at or before time, including the next track at an exact boundary.
	function predecessor(rows, start, time) {
		let lo = 0;
		let hi = rows.length;
		while (lo < hi) {
			const mid = Math.floor((lo + hi) / 2);
			if (start(rows[mid]) <= time) lo = mid + 1;
			else hi = mid;
		}
		return lo - 1;
	}

	function cueAt(time) {
		const cue = data.cues[predecessor(data.cues, (row) => row[1], time)];
		return cue && time < cue[2] ? byId("content-" + cue[0]) : null;
	}

	function timestamp(ms) {
		const whole = Math.floor(ms / 1000);
		const twoDigits = (value) => String(value).padStart(2, "0");
		return (
			Math.floor(whole / 3600) +
			":" +
			twoDigits(Math.floor(whole / 60) % 60) +
			":" +
			twoDigits(whole % 60)
		);
	}

	function scrollTo(element, block) {
		// Instant programmatic scroll is distinguishable from subsequent manual scroll.
		// It also honors readers who prefer reduced motion.
		element.scrollIntoView({ block, behavior: "instant" });
		lastScroll = window.scrollY;
	}

	function readingVisible() {
		return (
			!document.body.classList.contains("motion") || document.body.classList.contains("reading")
		);
	}

	function goToCue() {
		if (!readingVisible()) return;
		if (!active) {
			// An imported recording can begin before the first passage. Keep follow
			// enabled until speech starts, without marking untimed text as active.
			if (document.body.classList.contains("motion")) lastScroll = window.scrollY;
			return;
		}
		if (!document.body.classList.contains("motion")) {
			scrollTo(active, "nearest");
			return;
		}
		const style = getComputedStyle(active);
		const available =
			document.documentElement.clientHeight -
			parseFloat(style.scrollMarginTop) -
			parseFloat(style.scrollMarginBottom);
		scrollTo(active, active.offsetHeight > available ? "start" : "nearest");
	}

	function showPosition(time) {
		position.value = time;
		position.setAttribute("aria-valuetext", timestamp(time) + " of " + timestamp(data.duration));
		byId("clock").textContent = timestamp(time) + " / " + timestamp(data.duration);
	}

	function sectionAt(time) {
		return predecessor(sections, (section) => section.time, time);
	}

	function showSection(time) {
		const index = sectionAt(time);
		if (sectionIndex === index) return;
		sections[sectionIndex]?.link.removeAttribute("aria-current");
		sectionIndex = index;
		const section = sections[index];
		section?.link.setAttribute("aria-current", "location");
		currentSection.textContent = section?.title ?? (sections.length ? "Before first section" : "");
		previousSection.disabled = index < 1;
		nextSection.disabled = index >= sections.length - 1;
		if (mediaSession && typeof MediaMetadata === "function") {
			mediaSession.metadata = new MediaMetadata(
				section ? { title: section.title, album: bookTitle } : { title: bookTitle },
			);
		}
	}

	function display(time, mayScroll) {
		if (!scrubbing) showPosition(time);
		showSection(time);
		const next = cueAt(time);
		if (active === next) return;
		if (active) active.removeAttribute("aria-current");
		active = next;
		if (active) active.setAttribute("aria-current", "true");
		if (follow.checked && mayScroll && !document.hidden) goToCue();
	}

	function globalTime() {
		const track = data.tracks[trackIndex];
		// Chrome can report 16.652999 after requesting a 16.653 second chapter.
		return track.start_ms + Math.min(track.duration_ms, Math.round(audio.currentTime * 1000));
	}

	function save(time, force = false) {
		// An unchanged tab going away must not undo a newer pause in another tab.
		if (!engaged || time === savedTime) return;
		if (!force && Math.floor(time / 1000) === Math.floor(savedTime / 1000)) return;
		savedTime = time;
		try {
			localStorage.setItem(key, String(time === data.duration ? 0 : time));
		} catch {}
	}

	function saveCurrentPosition() {
		if (pending || audio.error || audio.seeking || audio.readyState < 1) return;
		const finished = audio.ended && trackIndex === data.tracks.length - 1;
		save(finished ? data.duration : globalTime(), true);
	}

	function playbackPosition() {
		return pending?.time ?? globalTime();
	}

	function syncMediaSession() {
		if (!mediaSession) return;
		mediaSession.playbackState = audio.paused || audio.ended ? "paused" : "playing";
		if (typeof mediaSession.setPositionState !== "function") return;
		mediaSession.setPositionState({
			duration: data.duration / 1000,
			playbackRate: audio.playbackRate,
			position: Math.min(data.duration, Math.max(0, playbackPosition())) / 1000,
		});
	}

	function tick() {
		if (pending || audio.error || !engaged || audio.readyState < 1) return;
		const time = globalTime();
		display(time, !audio.paused);
		save(time);
		syncMediaSession();
	}

	function fail(message) {
		revision++;
		clearTimeout(pending?.timer);
		pending = null;
		audio.pause();
		// A failed seek can stop short of the passage we previewed.
		if (!audio.error && audio.readyState >= 1 && !audio.seeking && audio.currentSrc === audio.src) {
			tick();
		} else {
			active?.removeAttribute("aria-current");
			active = null;
		}
		status.textContent = message;
	}

	function requestPlay(id) {
		audio.play().catch(() => {
			if (revision === id) {
				status.textContent =
					"Playback could not start. Try the play button or " + audioFiles() + ".";
			}
		});
	}

	function settle(intent) {
		if (pending !== intent) return;
		clearTimeout(intent.timer);
		pending = null;
		status.textContent = "";
		display(intent.time, follow.checked);
		save(intent.time, true);
		syncMediaSession();
		if (intent.play && intent.time < data.duration) requestPlay(intent.id);
	}

	function applyPending() {
		const intent = pending;
		if (!intent || audio.readyState < 1 || audio.currentSrc !== intent.url) return;
		if (!Number.isFinite(audio.duration) || intent.offset > audio.duration + seekTolerance) {
			fail(
				"This audio file does not match the timeline. Choose another section or " +
					audioFiles() +
					".",
			);
			return;
		}
		if (intent.phase === "metadata") {
			intent.phase = "seek";
			const target = Math.min(intent.offset, audio.duration);
			if (Math.abs(audio.currentTime - target) > 0.0005) audio.currentTime = target;
		}
		// A queued seeked event can belong to an older request. Check the current
		// source, latest target and the element's actual seeking state.
		if (!audio.seeking && Math.abs(audio.currentTime - intent.offset) <= seekTolerance)
			settle(intent);
	}

	function seek(time, play = pending ? pending.play : !audio.paused) {
		engaged = true;
		resume.hidden = true;
		const target = Math.min(data.duration, Math.max(0, time));
		const index = predecessor(data.tracks, (row) => row.start_ms, target);
		const track = data.tracks[index];
		const url = new URL(track.src, document.baseURI).href;
		const switching = index !== trackIndex || audio.error || audio.src !== url;
		clearTimeout(pending?.timer);
		const id = ++revision;
		const timer = setTimeout(() => {
			if (pending?.id === id) {
				fail("Audio did not reach this position. Try again or " + audioFiles() + ".");
			}
		}, seekTimeout);
		pending = {
			id,
			url,
			time: target,
			offset: (target - track.start_ms) / 1000,
			play,
			timer,
			phase: "metadata",
		};
		audio.pause();
		trackIndex = index;
		status.textContent = "Seeking audio…";
		display(target, follow.checked);
		if (switching) {
			audio.src = track.src;
			audio.load();
			audio.playbackRate = Number(speed.value);
		}
		applyPending();
	}

	audio.addEventListener("loadedmetadata", applyPending);
	audio.addEventListener("seeked", () => {
		if (!pending) {
			// Native controls can seek while paused, before the first play event.
			engaged = true;
			resume.hidden = true;
			tick();
			return;
		}
		applyPending();
		if (!pending || audio.seeking || pending.phase !== "seek" || audio.currentSrc !== pending.url)
			return;
		const ranges = Array.from({ length: audio.seekable.length }, (_, i) => [
			audio.seekable.start(i),
			audio.seekable.end(i),
		]);
		if (
			!ranges.some(
				([start, end]) => pending.offset >= start && pending.offset <= end + seekTolerance,
			)
		) {
			fail(
				"This part of the audio could not be reached. Try another position or " +
					audioFiles() +
					".",
			);
		}
	});
	audio.addEventListener("timeupdate", tick);
	audio.addEventListener("pause", () => {
		saveCurrentPosition();
		syncMediaSession();
	});
	audio.addEventListener("ratechange", syncMediaSession);
	window.addEventListener("pagehide", saveCurrentPosition);
	document.addEventListener("visibilitychange", () => {
		if (document.hidden) saveCurrentPosition();
	});
	audio.addEventListener("play", () => {
		engaged = true;
		resume.hidden = true;
		if (!pending) status.textContent = "";
		tick();
		if (follow.checked) goToCue();
	});
	// A timer can expire after the last timeupdate but before the queued
	// ended event, or while a seek is still awaiting metadata.
	player.addEventListener("spoken-sleep", () => {
		if (pending) pending.play = false;
		audio.pause();
		if (!pending && audio.ended && trackIndex + 1 < data.tracks.length) {
			seek(data.tracks[trackIndex + 1].start_ms, false);
		}
	});
	audio.addEventListener("ended", () => {
		if (pending || audio.error || !audio.ended) return;
		if (trackIndex + 1 < data.tracks.length) seek(data.tracks[trackIndex + 1].start_ms, true);
		else {
			display(data.duration, false);
			save(data.duration, true);
			syncMediaSession();
		}
	});
	audio.addEventListener("error", () => {
		if (audio.error) fail("Audio unavailable. Try seeking again or " + audioFiles() + ".");
	});

	function stepSection(direction) {
		const target = sections[sectionAt(playbackPosition()) + direction];
		if (target) seek(target.time);
	}

	function skip(offset) {
		seek(playbackPosition() + offset);
	}

	previousSection.addEventListener("click", () => stepSection(-1));
	nextSection.addEventListener("click", () => stepSection(1));
	byId("backward").addEventListener("click", () => skip(-skipMs));
	byId("forward").addEventListener("click", () => skip(skipMs));

	if (mediaSession && typeof mediaSession.setActionHandler === "function") {
		const actions = {
			play: () => {
				if (pending) pending.play = true;
				else requestPlay(revision);
			},
			pause: () => {
				if (pending) pending.play = false;
				audio.pause();
			},
			seekbackward: ({ seekOffset }) => skip(-(seekOffset ?? skipMs / 1000) * 1000),
			seekforward: ({ seekOffset }) => skip((seekOffset ?? skipMs / 1000) * 1000),
			seekto: ({ seekTime }) => {
				if (Number.isFinite(seekTime)) seek(seekTime * 1000);
			},
		};
		if (sections.length > 1) {
			actions.previoustrack = () => stepSection(-1);
			actions.nexttrack = () => stepSection(1);
		}
		for (const [name, handler] of Object.entries(actions)) {
			try {
				mediaSession.setActionHandler(name, handler);
			} catch {
				// Some browsers implement only a subset of the actions.
			}
		}
	}

	function persistBookmark(time, remove, message) {
		if (bookmarkStorage) {
			try {
				// A distinct key per position avoids overwriting other tabs' changes.
				if (remove) localStorage.removeItem(bookmarkKey + time);
				else localStorage.setItem(bookmarkKey + time, "1");
			} catch {
				bookmarkStorage = false;
			}
		}
		bookmarkStatus.textContent = bookmarkStorage
			? message
			: message + " Bookmarks are kept only while this page is open.";
	}

	function renderBookmarks() {
		const rows = bookmarks.map((time, index) => {
			const label = (sections[sectionAt(time)]?.title ?? bookTitle) + " · " + timestamp(time);
			const row = document.createElement("li");
			const jump = document.createElement("button");
			jump.type = "button";
			jump.textContent = label;
			jump.addEventListener("click", () => seek(time));
			const remove = document.createElement("button");
			remove.type = "button";
			remove.textContent = "Remove";
			remove.setAttribute("aria-label", "Remove bookmark " + label);
			remove.addEventListener("click", () => {
				const focused = document.activeElement === remove;
				bookmarks.splice(index, 1);
				persistBookmark(time, true, "Bookmark removed.");
				renderBookmarks();
				if (focused) (bookmarkList.children[index]?.firstElementChild ?? saveBookmark).focus();
			});
			row.append(jump, remove);
			return row;
		});
		bookmarkList.replaceChildren(...rows);
		byId("bookmarks-empty").hidden = rows.length > 0;
	}

	function loadBookmarks() {
		if (!bookmarkStorage) return;
		try {
			bookmarks = Object.keys(localStorage)
				.filter((key) => key.startsWith(bookmarkKey) && localStorage.getItem(key) === "1")
				.map((key) => key.slice(bookmarkKey.length))
				.filter((id) => /^(0|[1-9][0-9]*)$/.test(id) && Number(id) < data.duration)
				.map(Number)
				.sort((a, b) => a - b);
		} catch {
			bookmarkStorage = false;
			bookmarkStatus.textContent = "Bookmarks are kept only while this page is open.";
		}
	}
	loadBookmarks();
	window.addEventListener("storage", (event) => {
		if (!bookmarkStorage || (event.key !== null && !event.key.startsWith(bookmarkKey))) return;
		loadBookmarks();
		renderBookmarks();
	});
	saveBookmark.addEventListener("click", () => {
		const time = Math.floor(playbackPosition());
		if (time >= data.duration || audio.error || pending || audio.seeking) {
			bookmarkStatus.textContent = "Choose a playable position before saving a bookmark.";
			return;
		}
		if (bookmarks.includes(time)) {
			bookmarkStatus.textContent = "This position is already bookmarked.";
			return;
		}
		bookmarks.push(time);
		bookmarks.sort((first, second) => first - second);
		persistBookmark(time, false, "Bookmark saved.");
		renderBookmarks();
	});
	renderBookmarks();

	position.max = data.duration;
	position.addEventListener("input", () => {
		scrubbing = true;
		showPosition(Number(position.value));
	});
	position.addEventListener("change", () => {
		scrubbing = false;
		seek(Number(position.value));
	});
	function cancelScrub() {
		if (!scrubbing) return;
		scrubbing = false;
		showPosition(playbackPosition());
	}
	position.addEventListener("pointercancel", cancelScrub);
	position.addEventListener("blur", cancelScrub);
	speed.addEventListener("change", () => {
		audio.playbackRate = Number(speed.value);
	});
	document.querySelectorAll("nav a[data-seek]").forEach((link) => {
		link.addEventListener("click", (event) => {
			if (
				event.defaultPrevented ||
				event.button !== 0 ||
				event.metaKey ||
				event.ctrlKey ||
				event.shiftKey ||
				event.altKey
			)
				return;
			const section = byId(link.hash.slice(1));
			if (!section) return;
			event.preventDefault();
			seek(Number(link.dataset.seek));
			// Listen seeks in place. A transcript fragment would reopen Read on
			// reload, hiding the saved position and moving focus off the player.
			if (!readingVisible()) return;
			if (location.hash !== link.hash) history.pushState(null, "", link.hash);
			section.focus({ preventScroll: true });
			scrollTo(section, "start");
		});
	});
	document.querySelectorAll("button[data-seek]").forEach((button) => {
		button.addEventListener("click", () =>
			seek(Number(button.dataset.seek), button.hasAttribute("data-play") ? true : undefined),
		);
		button.hidden = false;
	});
	document.querySelectorAll(".passage-actions").forEach((actions) => {
		actions.hidden = false;
	});

	window.addEventListener(
		"scroll",
		() => {
			if (follow.checked && readingVisible() && Math.abs(window.scrollY - lastScroll) > 2) {
				follow.checked = false;
				follow.dispatchEvent(new Event("change"));
			}
			// Accumulate slow trackpad deltas until the gesture crosses the threshold.
			if (!follow.checked || !readingVisible()) lastScroll = window.scrollY;
		},
		{ passive: true },
	);
	follow.addEventListener("change", () => {
		if (follow.checked) goToCue();
	});
	byId("return").addEventListener("click", () => {
		follow.checked = true;
		goToCue();
	});
	try {
		const stored = Number(localStorage.getItem(key));
		if (Number.isInteger(stored) && stored > 0 && stored < data.duration) {
			resume.textContent = "Resume position " + timestamp(stored);
			resume.addEventListener("click", () => seek(stored, false));
			resume.hidden = false;
		}
	} catch {}

	new ResizeObserver(() => {
		document.documentElement.style.setProperty(
			"--player-clearance",
			player.offsetHeight + 12 + "px",
		);
	}).observe(player);
	display(0, false);
	byId("transport").hidden = false;
	currentSection.hidden = !sections.length;
	byId("bookmarks").hidden = false;
	byId("tools").hidden = false;
	byId("progress-row").hidden = false;
	if (audio.error) fail("Audio unavailable. Try playback again or " + audioFiles() + ".");
})();
