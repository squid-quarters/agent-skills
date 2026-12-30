// Perch. Feet sit at the origin. Shoulder, nape, bill and tail move about their own joints.
(() => {
	"use strict";
	const { PI, sin, cos, exp, max, min } = Math;
	const tau = PI * 2;
	const contours = new Map();
	function curve(d) {
		if (typeof d !== "string") return d;
		if (!contours.has(d)) contours.set(d, new Path2D(d));
		return contours.get(d);
	}
	const pulse = (x, c, w) => exp(-(((x - c) / w) ** 2));
	const cycle = (x) => x - Math.floor(x);
	const ease = (x) => {
		const q = max(0, min(1, x));
		return q * q * (3 - 2 * q);
	};
	const feather = "M0 0Q-1.7 4 0 10Q3 5 0 0Z";
	function tools(c) {
		function fill(d, color) {
			c.fillStyle = color;
			c.fill(curve(d));
		}
		function line(d, color, w) {
			c.strokeStyle = color;
			c.lineWidth = w;
			c.stroke(curve(d));
		}
		function ellipse(x, y, w, h, col, a = 0) {
			c.beginPath();
			c.ellipse(x, y, w, h, a, 0, tau);
			c.fillStyle = col;
			c.fill();
		}
		function at(x, y, a = 0, sx = 1, sy = sx) {
			c.save();
			c.translate(x, y);
			if (a) c.rotate(a);
			if (sx !== 1 || sy !== 1) c.scale(sx, sy);
		}
		function wash(x, y, u, v, ...colors) {
			const grad = c.createLinearGradient(x, y, u, v);
			colors.forEach((col, i) => grad.addColorStop(i / (colors.length - 1), col));
			return grad;
		}
		function flecks(pts, col) {
			for (const [x, y, r, s] of pts) {
				at(x, y, r, s, s);
				fill(feather, col);
				c.restore();
			}
		}
		return { fill, line, ellipse, at, wash, flecks };
	}
	function sprig(c, p, t, m, low = false) {
		const { at, fill, line, ellipse, wash } = p;
		const shade = wash(10, -6, 10, 9, "#A87D56", "#72543C", "#4D392E");
		// The twig thickens under the bird and tapers out to the last leaf.
		fill(
			"M-197 22Q-199 19 -192 17L-156 13Q-126 8 -94 8Q-70 8 -55 4C-32 -3 18 -10 47 -9Q89 -8 126 -20L188 -34Q194 -35 189 -32L130 -13Q115 -7 76 -2Q45 5 6 8L-44 16Q-71 22 -103 20Q-135 19 -174 26L-191 28Q-197 29 -197 22Z",
			shade,
		);
		fill("M-184 18Q-142 11 -107 12Q-73 13 -39 3Q-66 15 -105 15Q-135 14 -184 18Z", "#BE966B");
		fill("M-39 11Q14 1 58 -2Q41 4 2 7L-46 15Z", "#3B302B");
		fill("M77 -9Q98 -11 125 -18Q115 -13 77 -9Z", "#CFAB7B");
		fill("M-159 15Q-168 10 -174 5L-193 -3Q-195 -5 -191 -5Q-172 -2 -153 13Z", "#79573E");
		ellipse(-193, 22, 3.4, 5.5, "#C0976A", 0.24);
		ellipse(-192.4, 22, 1.5, 3.5, "#87634B", 0.26);
		line("M-131 16l11 -1M-97 10l13 1M57 -6l9 -1M103 -10l12 -3", "#BA906D", 1.3);
		line("M-61 7q-3 5 0 10M69 -6q1 1 0 5", "#5C3C2C", 1.8);
		// A few blades of eucalyptus, with a delayed response to the perch.
		at(
			low ? 158 : 116,
			low ? -26 : -13,
			0.025 * sin(t * 2 - 0.2) * m + (low ? 0.38 : 0),
			low ? 0.6 : 1,
		);
		line("M0 0Q25 -10 30 -39M19 -18Q41 -43 70 -37M34 -11Q65 -25 83 -22", "#805F42", 3.1);
		function leaf(x, y, angle, scale, lit, shade) {
			at(x, y, angle + 0.035 * m * sin(t * 2.2 + x), scale);
			fill("M0 0C11 -22 41 -20 66 -9C48 -6 30 20 0 0Z", wash(7, -13, 47, 8, lit, shade));
			fill("M0 0 Q30 -6 66 -9C50 -7 27 19 0 0Z", "#123E3529");
			line("M3 -1 Q24 -5 49 -7", "#F1EAC680", 1.2);
			c.restore();
		}
		leaf(29, -34, -1.35, 0.82, "#8DA674", "#375F50");
		leaf(46, -34, -0.48, 0.86, "#B1BE79", "#6C945B");
		leaf(62, -21, 0.32, 0.96, "#548069", "#244F47");
		leaf(31, -11, 0.97, 0.75, "#91AF82", "#48745F");
		c.restore();
	}
	function grip(c, p, x, y, size, light, dark) {
		const { at, fill, line, wash } = p;
		at(x, y, 0, size, size);
		fill("M-9 -10Q-14 -5 -15 1L-10 3L-1 -4Z", dark);
		for (const ix of [1, 0]) {
			at(ix * 8, ix * -0.6, 0, ix ? 0.89 : 1);
			fill("M-7 -9C4 -13 13 -8 13 2Q12 8 7 11C9 1 6 -4 -6 -2Z", wash(4, -10, 10, 8, light, dark));
			line("M9 6Q9 11 6 13", "#29232A", 2.2);
			line("M3 -7l3 -1M8 -3l2 -1", dark, 1.2);
			c.restore();
		}
		c.restore();
	}
	// Draw from the corner caught between the mandibles. The folded edges lag the grip.
	function paper(c, p, t, strength, trail) {
		const { at, fill, line, wash } = p;
		const wave = strength * (3.7 * sin(t * 4.1) + 2.8 * sin(t * 7.5 + 0.3));
		const flap = wave + (trail ? 6.4 : 2.8) * strength * sin(t * 6 - 1.6);
		const corner = trail ? -5 : 7;
		// The narrow rear flap, the broad front face and the embossed fold have separate hems.
		const back = new Path2D();
		back.moveTo(-2, 0);
		back.quadraticCurveTo(-17, -7, -20, 11);
		back.quadraticCurveTo(-24, 33, -41 + flap, 54);
		back.lineTo(-15 + wave, 49);
		back.lineTo(3, 22);
		back.closePath();
		fill(back, wash(-30, 49, 2, 10, "#CCD3D6", "#F5F7F7", "#AFB8BF"));
		line(back, "#A8B2B8", 1.25);
		const front = new Path2D();
		front.moveTo(-13, 11);
		front.quadraticCurveTo(-23, 1, -10, -4);
		front.quadraticCurveTo(-2, -7, 5, -5);
		front.bezierCurveTo(14, -11, 24, -6, 26, 8);
		front.bezierCurveTo(40 + wave * 0.18, 29, 43 + flap, 64, 57 + flap, 79 + corner);
		front.quadraticCurveTo(43 + flap, 89 + corner, 32 + wave, 85 + corner);
		front.lineTo(27 + wave, 91 + corner);
		front.lineTo(24 + wave, 86 + corner);
		front.bezierCurveTo(10 + wave, 87 + corner, -6 + wave, 80 + corner, -24 + wave, 80 + corner);
		front.bezierCurveTo(-22 + wave, 62, -14 + flap * 0.3, 34, -13, 11);
		front.closePath();
		fill(front, wash(-26, 50, 45, 37, "#D3DADD", "#FAFBFA", "#FCFCFB", "#D7DFE3", "#F7F8F8"));
		line(front, "#9AA6AD", 1.25);
		c.save();
		c.clip(front);
		// Sheer pleats move with the paper, without moving the pinched top.
		const crease = new Path2D();
		crease.moveTo(8, 0);
		crease.bezierCurveTo(9, 30, 29 + flap, 56, 26 + wave, 94);
		crease.quadraticCurveTo(44 + wave, 72, 15, 12);
		crease.closePath();
		fill(crease, "#9DAAB64F");
		at(0, 0);
		c.transform(1, 0, wave / 85, 1, 0, 0);
		fill("M-11 4Q-5 14 -15 54L-13 84L-24 81Q-11 53 -11 4Z", "#B1BDC461");
		fill("M-8 0Q1 4 2 8L-4 59L-5 23Z", "#C6CFD572");
		fill("M15 0Q30 21 37 43Q20 11 15 0Z", "#FFFFFF");
		line("M-19 78Q4 81 18 83M-5 10Q-13 36 -12 56M20 8Q29 18 33 30", "#FFFFFF", 1.7);
		line("M-18 74Q0 77 16 78", "#CDD6DC", 1);
		for (let i = 0; i < 3; i++) {
			at(-4 + i * 4, 28 + 18 * i, 0.26, 0.82);
			for (let j = 0; j < 4; j++) {
				c.rotate(PI / 2);
				line("M0 0 C-9 -2 -3 -12 0 -5 C4 -12 9 -2 0 0", "#B8C5CC93", 1);
				line("M-3 -2Q-6 -4 -4 -6", "#FFFFFF", 1.45);
			}
			c.restore();
		}
		c.restore();
		c.restore();
	}
	function eye(c, p, x, y, rx, ry, lid, ring, iris) {
		const { at, ellipse, line, fill } = p;
		at(x, y, 0, rx, ry);
		ellipse(0, 0, 1, 1, ring);
		ellipse(0, 0.025, 0.8, 0.8, iris);
		const opening = max(0.04, 1 - lid);
		c.save();
		c.scale(1, opening);
		ellipse(0, 0, 0.78, 0.79, iris);
		ellipse(0.038, -0.012, 0.545, 0.57, "#161622");
		ellipse(-0.18, -0.27, 0.205, 0.19, "#FAFCFF");
		ellipse(0.28, 0.2, 0.069, 0.069, "#F4ECDE");
		c.restore();
		if (lid > 0.2) line("M-.66 0Q0 .25 .66 0", "#2C2831", 0.16 * lid);
		c.restore();
	}
	// The almond rotates in the near foot. Its pointed end is the bite target.
	function almond(c, p, angle, nip) {
		const { at, fill, line, wash, ellipse } = p;
		at(0, 0, angle);
		fill(
			"M1 -1 C7 -1 19 18 17 30Q16 43 5 45 C-7 46 -15 39 -14 27 C-14 14 -3 6 1 -1Z",
			wash(-12, 31, 14, 13, "#844220", "#B46122", "#DD9141", "#AF571D"),
		);
		fill("M1 0 Q14 17 14 27 Q8 8 1 0Z", "#FDCA7C");
		fill("M1 0 C-3 7 -10 9 -12 23Q-10 8 1 0Z", "#8B471D");
		line("M3 6Q-7 19 -5 35M6 10Q4 21 7 27M-6 13Q-11 20 -10 29M9 18Q13 26 11 34", "#88421EC5", 1.32);
		line("M0 9Q-4 18 -3 22M4 17Q3 22 6 32M11 17L13 23M-8 19L-9 25", "#F1B461", 1.5);
		fill("M1 -1 L6 4 L1 6L-3 4Z", "#FFE3A8");
		at(2, 34, 0.06 + 0.13 * nip);
		line("M-11 4Q-14 0 -15 -7 M-4 9Q-1 -4 9 -6 M4 8Q11 8 14 0", "#413E3D", 7.7);
		line("M-11 3Q-14 0 -15 -6M-4 8Q-1 -3 8 -6M5 8Q11 7 14 1", "#9D9082", 4.9);
		line("M-14 -7Q-12 -12 -8 -12M9 -6Q14 -6 15 -1M14 0L13 -2", "#3B352F", 2.35);
		line("M-11 1L-14 2M-3 2L0 4M1 -3L4 0M10 3L13 5", "#6E635D", 1);
		c.restore();
		c.restore();
	}
	// Raspberry bends forward against the weight of the tissue. The gaze faces
	// the viewer even while the body stays sideways.
	function raspberry(c, p, a) {
		const { at, fill, line, wash, ellipse, flecks } = p;
		const { t, run, voice, mark, kick, breathe, watch, sway, blink } = a;
		at(0, 0, 0, 1.14, 1.22);
		fill("M-17 -43Q-16 -16 -23 -7L-4 -3L7 -35Z", "#54494E");
		fill("M21 -44L31 -10L45 -10L42 -45Z", "#4D464A");
		at(1, -6, 0.011 * breathe + 0.047 * watch - 0.018 * sway + 0.023 * voice - 0.034 * mark);
		// Folded, square red tail visible behind the wing.
		at(-85, -65, -0.042 * breathe - 0.077 * watch + 0.19 * mark);
		fill("M-2 -15 Q-50 4 -114 15L-109 40 Q-51 45 18 17Z", "#841636");
		fill(
			"M15 -3Q-64 7 -110 25L-103 53Q-24 47 26 16Z",
			wash(-100, 34, -5, 9, "#E54332", "#A51830", "#600E2C"),
		);
		fill("M-99 41Q-67 40 -23 21L-107 29L-103 37Z", "#C42B35");
		fill("M-110 25L-108 25L-99 53L-103 53Z", "#FF9557");
		c.restore();
		// Indigo collar, blue belly, and the patch of scarlet beneath the tail.
		at(0, -4 - 2.7 * mark, 0, 1 + 0.008 * breathe, 1 + 0.012 * breathe);
		fill(
			"M-102 -50 C-83 -97 -33 -153 29 -158C84 -166 106 -134 95 -86C90 -30 43 -13 13 -14Q-58 -17 -102 -50Z",
			wash(-62, -51, 76, -84, "#1E184B", "#183180", "#2443BA", "#244DCC"),
		);
		fill("M-99 -57Q-69 -48 -26 -34L-11 -15L-33 -17Q-78 -33 -99 -57Z", "#C92231");
		fill("M-62 -33Q-45 -30 -28 -30Q-11 -46 13 -40L-2 -14Q-19 -11 -41 -20Z", "#81102C");
		fill("M8 -18Q64 -35 56 -66Q94 -110 76 -135Q104 -108 87 -64Q70 -20 8 -18Z", "#1843A5");
		fill("M31 -154Q52 -170 87 -150L68 -117L29 -110Z", "#292163");
		flecks(
			[
				[51, -49, 0.72, 0.7],
				[59, -52, 0.76, 0.85],
				[47, -41, 0.7, 0.64],
				[63, -43, 0.94, 0.6],
				[30, -32, 0.84, 0.67],
			],
			"#7FA5EE9A",
		);
		c.restore();
		// Wing coverts pass over one another in shallow arcs.
		const flutter = run * pulse(cycle(t / 5.82), 0.45, 0.052) * (0.52 + 0.48 * cos(t * 28));
		at(23, -119, -0.018 * breathe - 0.025 * watch + 0.155 * mark + 0.048 * flutter);
		for (let i = 0; i < 6; i++) {
			at(-66, 27, 0.094 * i + 0.018 * i * mark, 1 - i * 0.043, 1);
			fill(
				"M13 -18Q-65 -4 -102 37Q-112 46 -100 47Q-32 46 26 9Z",
				["#1E2D75", "#332254", "#561938", "#781233", "#90112F", "#9B1B31"][i],
			);
			c.restore();
		}
		fill(
			"M17 -28C-42 -48 -118 8 -161 57Q-162 62 -129 64 Q-72 88 -12 60 C25 44 41 -13 17 -28Z",
			wash(-118, 52, -34, -22, "#73192D", "#8C1D32", "#B22631", "#B91C30"),
		);
		for (let row = 0; row < 4; row++) {
			const tint = ["#8D1B32", "#A32232", "#B02734", "#C52A35"][row];
			for (let i = 0; i < 6 - row; i++) {
				at(
					-102 + row * 16 + 21 * i,
					41 - row * 15 + 2 * i - (i - 2) * (i - 2) * 1.55,
					0.19 - i * 0.105 + 0.12 * row,
					0.88 - row * 0.05,
					0.86 - row * 0.04,
				);
				fill("M-35 9Q-11 -13 17 -12Q20 1 7 11Q-13 20 -36 14Z", tint);
				fill("M-36 14Q-3 19 5 5Q-4 21 -36 14Z", "#EE6A535C");
				c.restore();
			}
		}
		fill(
			"M-110 13 C-68 -21 -29 -46 8 -37 C35 -33 36 -7 21 10Q-9 23 -39 9Q-11 9 -7 3 Q-25 9 -58 4L-48 1Q-75 5 -110 13Z",
			wash(-42, -36, -23, 13, "#D93637", "#BC2231", "#9E152C"),
		);
		flecks(
			[
				[-52, -11, 1.07, 0.79],
				[-41, -17, 1.16, 0.86],
				[-32, -12, 1.3, 0.6],
				[-69, 10, 1.1, 0.72],
				[-38, 14, 1.1, 0.85],
				[-60, 23, 1.15, 0.73],
				[-80, 18, 1.04, 0.91],
			],
			"#FA776568",
		);
		c.restore();
		// A low continuous neck. The head turns inside the collar.
		fill(
			"M29 -121Q32 -147 58 -156Q92 -159 109 -134 Q129 -101 89 -56 Q72 -33 41 -33Q27 -62 29 -121Z",
			wash(35, -139, 76, -52, "#5D1330", "#BA1528", "#96102B"),
		);
		c.restore();
		c.restore();
		// Branch behind the grasp, in front of the tail.
		at(0, -1, 0, 0.97, 1);
		sprig(c, p, t, run + mark, true);
		c.restore();
		grip(c, p, -18, 0.5, 1.14, "#8C8481", "#453D43");
		grip(c, p, 35, -3.4, 1.09, "#958982", "#4C4247");
		at(0, 0, 0, 1.15);
		const angle =
			0.046 + 0.067 * breathe + 0.155 * watch - 0.205 * sway - 0.095 * kick - 0.105 * mark;
		const bow =
			run * (ease((cycle(t / 5.65) - 0.22) / 0.095) - ease((cycle(t / 5.65) - 0.42) / 0.13));
		at(
			80 + 5 * watch - 4 * mark + 3 * breathe,
			-116 + 8 * bow + 2 * breathe - 4 * voice - 8 * mark,
			angle,
		);
		fill(
			"M-48 -3C-44 -34 -27 -51 0 -52C36 -54 55 -36 55 -8Q55 19 42 31Q24 55 7 61 Q-4 66 -28 73Q-53 41 -48 -3Z",
			wash(-43, 19, 40, -31, "#BF0E2A", "#E0202E", "#F03432", "#EE292E"),
		);
		fill("M-47 9Q-39 46 -21 54L-30 55Q-14 64 3 62L-26 75Q-47 62 -47 9Z", "#B40F29");
		fill("M-28 -39 Q-6 -57 22 -47Q1 -47 -10 -42L-8 -45Z", "#FF6350");
		flecks(
			[
				[-27, 20, -0.25, 0.8],
				[-29, 30, -0.26, 0.92],
				[-23, 27, -0.27, 0.64],
				[-17, 36, -0.19, 0.74],
				[-17, 22, -0.21, 0.6],
				[-36, 14, -0.4, 0.76],
				[-4, -40, 0.45, 0.56],
				[-13, -32, 0.27, 0.57],
			],
			"#FE775B96",
		);
		eye(c, p, -24 - 2 * sway, -11, 5.7, 7.35, blink, "#75B5D8", "#662C20");
		eye(c, p, 47 - sway, -10, 4.55, 6.45, blink, "#6397B5", "#582B21");
		// Warm ivory tip and slate-black bill. The paper is gripped behind the tip.
		at(12, 0, 0.012, 1, 1);
		fill("M-16 3Q-24 27 -10 36 Q1 44 15 32 Q24 20 17 8Z", "#351D23");
		at(
			0,
			31,
			-angle * 0.8 + 0.085 * sin(3.1 * t - 0.45) * run + 0.17 * bow + 0.21 * mark,
			0.97,
			1.02,
		);
		paper(c, p, t, run + 0.28 * mark, false);
		c.restore();
		fill(
			"M-21 4Q-20 -9 -4 -10Q14 -12 21 2C23 11 14 25 5 39Q0 48 -4 40Q-21 19 -21 4Z",
			wash(-20, 4, 20, 3, "#685456", "#39404A", "#1F202B", "#191A25"),
		);
		fill("M-18 1Q-16 -8 -2 -8Q-10 2 -9 16Q-15 11 -18 1Z", "#949292");
		fill("M-10 29Q-3 34 9 32Q4 42 1 44Q-3 43 -10 29Z", "#EBB658");
		ellipse(-11, -6, 2.1, 1.1, "#39292E", -0.4);
		ellipse(10, -6, 2, 1, "#26202A", 0.45);
		c.restore();
		c.restore();
		c.restore();
	}
	function conure(c, p, a, k) {
		const { t, run, voice, mark, kick, breathe, watch, sway, blink } = a;
		const { fill, line, at, ellipse, flecks, wash } = p;
		const u = t % 4.36;
		const reach = k ? 0 : run * (ease((u - 0.34) / 0.54) - ease((u - 1.89) / 0.48));
		const bite = k
			? 0
			: reach *
				(pulse(u, 1.01, 0.064) +
					pulse(u, 1.25, 0.072) +
					pulse(u, 1.57, 0.058) +
					pulse(u, 1.77, 0.068));
		const glance = k ? run * (ease((u - 0.92) / 0.23) - ease((u - 1.64) / 0.32)) : 0;
		const scale = k ? 0.707 : 0.761;
		const plum = k
			? ["#513D33", "#775339", "#956638", "#BD8343"]
			: ["#55584D", "#756F5E", "#9B9278", "#B6AC95"];
		const light = k ? "#E5AB9A" : "#9D9081",
			dark = k ? "#A9584B" : "#433E41";
		// Lean from the ankle. The almond and the bill are solved in the same body space.
		at(0, 0, 0, scale);
		fill("M-8 -45Q8 -32 4 -2L-6 -1L-24 -25Z", dark);
		if (k) fill("M21 -32L34 -35L36 -5L26 -6Z", dark);
		at(
			0,
			-2 - 2 * mark,
			0.013 * breathe + 0.026 * watch - 0.048 * sway + 0.032 * reach + 0.026 * glance,
		);
		at(-49, -61, -0.024 * breathe + 0.055 * glance + 0.049 * reach + 0.15 * mark);
		fill(
			"M-7 -8Q-68 39 -186 156Q-191 164 -178 163Q-88 146 13 26Z",
			wash(
				-185,
				157,
				-8,
				23,
				...(k ? ["#AA1D3A", "#E45249", "#751924"] : ["#133D48", "#2F7051", "#485B26"]),
			),
		);
		fill("M-186 162Q-93 73 -20 23Q-84 95 -186 162Z", k ? "#ED6A51" : "#8AB445");
		fill("M-159 154Q-101 113 -4 19Q-59 94 -159 154Z", k ? "#C43139" : "#407B30");
		fill("M-124 138Q-44 83 9 24Q-31 96 -124 138Z", k ? "#9E1E36" : "#405837");
		c.restore();
		const coat =
			"M-93 -27 C-71 -75 -58 -135 -6 -167Q16 -181 27 -200Q48 -205 76 -180Q78 -147 86 -128C98 -84 65 -35 29 -24Q2 -13 -19 -22 L-47 -20 L-40 -30L-72 -19 L-66 -30Z";
		fill(
			coat,
			k
				? wash(32, -161, 14, -21, "#B9804A", "#FFD96C", "#FFC635", "#EF6232")
				: wash(-52, -129, 63, -33, "#34762F", "#70AB2E", "#9CCA32", "#D3D833"),
		);
		c.save();
		c.clip(curve(coat));
		if (k) {
			fill(
				"M-17 -124C25 -108 47 -110 94 -143L85 -98Q58 -76 0 -83Z",
				wash(75, -133, 45, -79, "#9E6446", "#CD956B", "#FDCE79"),
			);
			fill(
				"M-20 -69Q-1 -72 15 -58Q26 -69 39 -61Q44 -75 59 -69L74 -72Q53 -28 14 -20Q-8 -14 -45 -22Z",
				"#D73528",
			);
			fill("M-18 -57Q1 -51 20 -43Q37 -42 56 -53Q33 -21 -8 -22Z", "#AB2524");
			for (let row = 0; row < 5; row++) {
				for (let j = 0; j < 5; j++) {
					at(13 + 16 * j + 7 * (row % 2), -137 + 12 * row - j * 2, -0.19, 1 - 0.026 * row);
					fill("M-9 -3Q0 6 9 -3Q2 11 -9 -3Z", row < 3 ? "#865438" : "#CA843D");
					line("M-7 1Q1 9 8 0", "#FFF2B295", 1.55);
					c.restore();
				}
			}
		} else {
			fill(
				"M-3 -176L24 -193Q41 -183 74 -166Q66 -144 96 -125Q64 -128 48 -136L58 -128Q5 -137 -3 -176Z",
				"#6C913D",
			);
			flecks(
				[
					[66, -102, 0.18, 0.78],
					[72, -97, 0.24, 0.72],
					[58, -97, 0.2, 0.82],
					[66, -88, 0.36, 0.83],
					[52, -88, 0.22, 0.78],
					[42, -91, 0.23, 0.6],
					[41, -72, 0.16, 0.67],
					[56, -76, 0.39, 0.61],
					[33, -80, 0.15, 0.87],
				],
				"#D3E850A0",
			);
		}
		c.restore();
		fill("M-37 -46C-11 -59 6 -51 10 -23L-1 -14L-14 -15Z", k ? "#FBC246" : "#86B12B");
		// Pointed green wings and darker flight feathers, tucked close to the back.
		const flick = mark + 0.21 * run * pulse(u, 2.84, 0.23) * (0.6 + 0.4 * sin(t * 21));
		at(-10, -139, 0.03 * watch - 0.026 * sway + 0.23 * flick);
		const tones = k
			? ["#165F4A", "#287D4D", "#488F47", "#639E45", "#80AE47", "#97BC52"]
			: ["#215427", "#367321", "#46932A", "#57A727", "#70B62A", "#87C438"];
		for (let i = 0; i < 5; i++) {
			at(-43, 61, 0.053 * i + 0.03 * flick * i, 1 - 0.048 * i);
			fill(
				"M-10 -34Q-35 2 -96 91Q-98 97 -90 94Q-4 54 17 0Z",
				[k ? "#165853" : "#142F43", k ? "#277170" : "#254791", tones[0], tones[1], tones[1]][i],
			);
			c.restore();
		}
		fill(
			"M-106 132Q-81 60 -56 17C-30 -24 29 -25 36 7 Q55 78 -106 132Z",
			wash(-70, 111, 23, 2, tones[0], tones[2], tones[4]),
		);
		for (let j = 0; j < 4; j++)
			for (let i = 0; i < 5; i++) {
				at(
					-64 + j * 10 + i * 18,
					68 - j * 18 - i * 3,
					0.32 - i * 0.05 + j * 0.06,
					0.93 - j * 0.08,
					1 - j * 0.05,
				);
				fill("M-13 -11 C-16 9 -19 21 -27 33 Q-8 34 10 6Q15 -19 -13 -11Z", tones[1 + j]);
				fill("M-27 33Q-13 28 5 10Q-1 23 -27 33Z", tones[j + 2]);
				c.restore();
			}
		fill(
			"M-62 23Q-37 -9 -5 -17Q22 -29 34 7Q25 21 6 24L14 14Q9 22 -13 27L-5 13Q-24 30 -41 31L-32 19Z",
			wash(-51, 20, 21, -12, tones[2], tones[4], tones[5]),
		);
		flecks(
			[
				[-34, 8, 0.9, 1.1],
				[-23, 4, 0.7, 1.2],
				[-5, -4, 0.7, 0.96],
				[9, 0, 0.6, 0.92],
				[14, 8, 0.69, 0.75],
				[-36, 39, 0.81, 0.88],
				[-15, 26, 0.85, 0.9],
				[-56, 55, 0.72, 1.16],
			],
			"#B4DB746E",
		);
		c.restore();
		// A long nape runs into the mantle rather than forming a round head.
		const tilt =
			(k ? -0.04 : 0.023) +
			0.108 * breathe -
			0.14 * watch +
			0.15 * sway +
			0.38 * reach +
			0.09 * bite +
			0.18 * glance -
			0.09 * mark -
			0.09 * kick;
		const hx = (k ? 39 : 46) + 2.5 * breathe + 4 * watch + 7 * reach,
			hy = (k ? -135 : -137) - 2 * voice - 4 * mark + 3 * bite;
		at(hx, hy, tilt);
		at(5, -38);
		fill(
			"M-69 25 C-51 6 -56 -32 -15 -42Q27 -56 47 -22Q59 3 48 19Q38 39 27 54Q-7 56 -41 31L-38 37Z",
			wash(-46, 15, 15, -45, ...plum),
		);
		if (k) {
			fill(
				"M-47 20Q-29 -12 7 -17Q24 -24 44 -11Q57 12 38 39L29 53Q6 45 -17 41L-11 35Q-31 35 -47 20Z",
				wash(8, -18, -15, 41, "#8F793C", "#948443", "#D5AD66"),
			);
			fill("M-5 24Q16 34 43 18L28 54Q6 51 -19 39L-6 37L-26 31Z", "#D99955");
			fill("M-35 -24Q-4 -57 30 -33Q-3 -45 -35 -24Z", "#C68D52");
		} else {
			fill("M-59 23Q-41 12 -43 -10Q-33 17 -10 27Q-19 29 -29 26L-16 41Q-38 42 -59 23Z", "#66724B");
			fill("M-19 20Q2 32 36 17L41 34L26 53Q4 50 -19 40Q-7 40 0 36Z", "#948772");
		}
		flecks(
			[
				[-21, -27, 0.58, 0.79],
				[-28, -16, 0.14, 0.8],
				[-11, -36, 0.43, 0.7],
				[3, -37, 0.45, 0.54],
				[-11, -25, 0.44, 0.69],
				[-6, -18, 0.26, 0.71],
				[-16, -10, 0.13, 0.76],
				[-35, -9, 0.11, 0.92],
				[-29, -3, -0.19, 0.78],
				[-17, 3, -0.1, 0.62],
				[-31, 10, -0.48, 0.77],
				[-20, 14, -0.54, 0.86],
				[-10, 17, -0.76, 0.89],
				[-5, 26, -0.8, 0.79],
				[1, 31, -0.75, 0.65],
				[6, 39, -0.77, 0.68],
				[14, 32, -0.72, 0.86],
			],
			k ? "#FFDB884F" : "#E6DBB789",
		);
		fill("M-3 -14Q14 -25 27 -16Q35 -10 30 3Q25 10 13 7Q6 4 -3 -14Z", "#FAF8ED");
		eye(c, p, 18, -7, 10.25, 10.25, blink, "#E8E8D9", k ? "#754527" : "#8E8173");
		at(34, 7);
		fill("M-8 8Q-2 -4 10 -3L23 12Q18 27 1 25Q-12 23 -8 8Z", k ? "#B97855" : "#363943");
		fill("M-6 12Q1 5 12 12Q8 20 -5 17Z", k ? "#F5C293" : "#555C63");
		c.restore();
		c.restore();
		c.restore();
		if (!k) {
			// Transform the bite point out of the head joint, so the nut meets the moving bill.
			const dx = 57,
				dy = -9;
			const biteX = hx + dx * cos(tilt) - dy * sin(tilt),
				biteY = hy + dx * sin(tilt) + dy * cos(tilt);
			const x = (1 - reach) * 105 + reach * biteX;
			const y = (1 - reach) * (-94 + 3 * breathe) + reach * (biteY + 1.5 - 4 * bite);
			const turn = 0.21 - 0.18 * reach - 0.11 * bite + 0.036 * breathe;
			const wristX = x + 2 * cos(turn) - 35 * sin(turn),
				wristY = y + 35 * cos(turn) + 2 * sin(turn);
			const leg = new Path2D();
			leg.moveTo(36, -42);
			leg.quadraticCurveTo(76, -31 - 17 * reach, wristX, wristY);
			line(leg, dark, 12);
			line(leg, light, 7);
			fill(
				"M-6 -37Q17 -65 44 -57Q53 -52 65 -53L61 -48L68 -47L61 -38L64 -34Q37 -19 -6 -37Z",
				wash(9, -41, 60, -39, "#A3C52C", "#C9D438", "#A7B82E"),
			);
			flecks(
				[
					[38, -47, -0.84, 0.72],
					[49, -49, -0.83, 0.8],
					[49, -39, -1.5, 0.7],
				],
				"#F6E776",
			);
			at(x, y);
			almond(c, p, turn, bite);
			c.restore();
		}
		// Compact rounded upper bill. The short overlap covers the almond at contact.
		at(hx, hy, tilt);
		at(39, -31, -0.04);
		fill(
			"M-3 2Q-3 -7 10 -10C27 -13 33 0 31 10 Q29 19 19 25Q14 27 14 22Q18 15 9 12Q-3 10 -3 2Z",
			wash(
				11,
				-8,
				24,
				23,
				...(k ? ["#FFE5C9", "#EABE9C", "#BA7657"] : ["#858181", "#454856", "#282839"]),
			),
		);
		fill("M-1 0Q4 -13 21 -8Q10 -8 6 1Z", k ? "#FAE5CD" : "#B6ADA0");
		ellipse(7, -4, 2.25, 1.22, k ? "#B67A63" : "#383337", -0.4);
		c.restore();
		c.restore();
		c.restore();
		c.restore();
		sprig(c, p, t, run + mark);
		grip(c, p, -6, 0, scale, light, dark);
		if (k) grip(c, p, 28, -3, scale, light, dark);
	}
	window.drawPerch = (c, s) => {
		const r = s.bird === "raspberry",
			k = s.bird === "kumquat";
		const t = s.reduced ? 0 : s.t,
			run = s.reduced ? 0 : s.run,
			voice = s.reduced ? 0 : s.energy;
		const phase = cycle(t / (r ? 6.5 : k ? 4.9 : 5.13) + (r ? 0 : k ? 0.16 : 0.36));
		const watch = run * (ease((phase - 0.095) / 0.06) - ease((phase - 0.25) / 0.11));
		const sway = run * (ease((phase - 0.49) / 0.06) - ease((phase - 0.68) / 0.12));
		const breathe = run * (sin(t * (r ? 2.27 : k ? 2.83 : 2.54)) + 0.18 * sin(t * 4.3));
		const blink = run * pulse(cycle(t / (r ? 3.9 : k ? 2.63 : 3.3) + 0.32), 0.72, 0.023);
		const p = tools(c);
		const state = {
			t,
			run,
			voice,
			watch,
			sway,
			breathe,
			blink,
			kick: s.reduced ? 0 : s.kick,
			mark: s.reduced ? 0 : s.jump,
		};
		c.save();
		c.lineJoin = c.lineCap = "round";
		c.translate(r ? 298 : 297, (r ? 239 : k ? 240 : 244) + breathe - 2.6 * state.mark);
		if (r) raspberry(c, p, state);
		else conure(c, p, state, k);
		c.restore();
	};

	(() => {
		"use strict";

		const path = (definition) => new Path2D(definition);
		const paint = (ctx, shape, color) => {
			ctx.fillStyle = color;
			ctx.fill(shape);
		};
		const oval = (ctx, x, y, rx, ry, angle, color) => {
			ctx.fillStyle = color;
			ctx.beginPath();
			ctx.ellipse(x, y, rx, ry, angle, 0, Math.PI * 2);
			ctx.fill();
		};

		const bodies = {
			raspberry: {
				scale: 1.05,
				cadence: 2.04,
				burst: 5.7,
				tilt: 0,
				torso: "#a41837",
				mantle: "#ce153c",
				chest: "#2d44bd",
				belly: "#25348b",
				collar: "#4961d4",
				shoulder: "#d5364c",
				crown: "#e92c43",
				light: "#f65650",
				cheek: "#bb1534",
				throat: "#ce1734",
				eyeRing: "#a3c8f1",
				iris: "#463634",
				pupil: "#161420",
				beak: ["#322938", "#4b424a", "#231c2a", "#1e1a24"],
				feet: ["#45374c", "#665067"],
				tail: ["#732039", "#9f263d", "#c33447"],
				primaries: ["#241e59", "#302467", "#3c337c", "#474399", "#5356aa", "#403782", "#36265f"],
				tips: ["#3345a6", "#3b4ebd", "#485ac7", "#5570d7", "#5265ce", "#5361be", "#69438a"],
				midwing: ["#661b43", "#852049", "#9f2450", "#bf3153", "#dc4157"],
				far: ["#45234d", "#593059", "#713753", "#bc334a"],
			},
			herb: {
				scale: 0.725,
				cadence: 2.7,
				burst: 4.7,
				tilt: -0.028,
				torso: "#546629",
				mantle: "#647d33",
				chest: "#afc14e",
				belly: "#829b30",
				collar: "#92a048",
				shoulder: "#a0b953",
				crown: "#68604f",
				light: "#83745e",
				cheek: "#534d42",
				throat: "#6d644a",
				eyeRing: "#f4edda",
				iris: "#6d4534",
				pupil: "#211c1b",
				beak: ["#3c3833", "#5b5145", "#2b2925", "#2b2625"],
				feet: ["#62554e", "#87725e"],
				tail: ["#45582a", "#698139", "#91a74d"],
				primaries: ["#354935", "#465b39", "#50723c", "#5b7d44", "#6e914a", "#567843", "#4a6636"],
				tips: ["#425877", "#49648f", "#4768a0", "#5579a5", "#6383a4", "#6286a1", "#5b775b"],
				midwing: ["#4d6b35", "#597c37", "#749640", "#8dae50", "#a9c25b"],
				far: ["#394b2e", "#465a35", "#5e713a", "#839846"],
			},
			kumquat: {
				scale: 0.675,
				cadence: 2.88,
				burst: 4.5,
				tilt: -0.065,
				torso: "#6d7835",
				mantle: "#8b974e",
				chest: "#f3b878",
				belly: "#ed6544",
				collar: "#ffcc86",
				shoulder: "#9fb05a",
				crown: "#8f6044",
				light: "#b67c55",
				cheek: "#edbc93",
				throat: "#f7ca97",
				eyeRing: "#fff1d5",
				iris: "#8d4730",
				pupil: "#281b1e",
				beak: ["#f2cfad", "#ffe2bd", "#cf9b7e", "#b5826b"],
				feet: ["#8f6257", "#bc8772"],
				tail: ["#ad3d3c", "#cc5146", "#f07056"],
				primaries: ["#315242", "#3f674c", "#427651", "#558159", "#65965d", "#598859", "#4d724a"],
				tips: ["#315e65", "#367b83", "#488491", "#528899", "#5d90a0", "#61938c", "#5a876c"],
				midwing: ["#4f7141", "#6b8d4a", "#7c9b50", "#96ab64", "#acbc73"],
				far: ["#354b32", "#465b3b", "#5d7648", "#86925a"],
			},
		};

		const tailBroad = [
			path("M319 205 C281 207 207 232 128 244 L137 269 C166 268 236 246 318 221 Z"),
			path("M315 206 C270 214 192 231 113 234 L119 258 C179 256 252 236 315 217 Z"),
			path("M309 201 C248 214 164 227 120 229 L126 241 C195 240 263 220 309 213 Z"),
		];
		const tailPointed = [
			path("M319 205 C263 214 129 249 80 277 C156 267 257 241 320 219 Z"),
			path("M315 206 C247 214 133 248 68 279 C146 263 246 240 318 218 Z"),
			path("M311 203 C232 214 130 248 92 267 C158 252 243 232 315 214 Z"),
		];

		const anatomy = {
			back: path(
				"M279 179 C304 144 336 141 365 122 C378 111 387 102 404 98 C428 105 452 132 455 159 C450 202 418 230 377 236 C343 243 302 226 270 231 C250 233 228 241 216 238 C230 221 256 208 279 179 Z",
			),
			rump: path(
				"M221 236 C256 223 272 201 293 180 C318 160 339 157 359 146 C342 179 316 205 273 229 C254 229 234 239 221 236 Z",
			),
			breast: path(
				"M398 137 C424 128 452 132 455 156 C452 186 436 209 411 224 C378 245 345 238 312 230 C326 214 333 191 363 170 C380 159 392 157 398 137 Z",
			),
			belly: path(
				"M320 226 C353 223 389 219 411 204 C429 193 442 177 452 162 C445 190 436 213 402 229 C368 245 342 237 312 230 Z",
			),
			collar: path(
				"M392 141 C415 134 441 140 452 152 C454 160 449 174 444 182 C441 164 429 159 416 158 C400 158 391 162 377 168 C383 158 389 154 392 141 Z",
			),
			bib: path(
				"M402 143 C418 143 445 143 453 158 C453 176 443 188 429 197 C427 192 424 190 420 191 C416 198 408 202 403 201 C404 195 400 194 397 194 C391 202 384 202 380 202 C382 196 379 194 376 194 C369 202 364 202 359 201 C370 176 382 154 402 143 Z",
			),
			feet: path(
				"M317 222 C324 223 326 232 329 233 C332 232 341 230 344 234 C346 237 344 240 342 240 C341 235 335 237 330 238 C323 239 320 235 317 232 C319 236 317 241 313 241 C315 238 313 234 310 232 C307 228 312 224 317 222 Z",
			),
			toes: path(
				"M319 229 C323 230 324 235 328 235 C333 235 340 232 343 236 C338 234 333 237 328 237 C323 237 321 234 319 229 Z",
			),
			head: path(
				"M355 149 C368 136 372 121 379 106 C389 84 410 77 434 79 C456 80 473 90 481 110 C485 131 473 146 454 153 C439 161 424 158 405 160 C388 162 378 169 354 173 C364 164 365 157 355 149 Z",
			),
			conureHead: path(
				"M359 149 C372 132 371 119 381 106 C394 89 415 82 437 84 C462 86 474 99 480 116 C485 136 468 153 449 158 C431 164 417 158 396 164 C380 170 366 171 354 175 C364 163 368 156 359 149 Z",
			),
			forehead: path(
				"M377 113 C385 89 409 76 434 79 C449 80 467 87 475 99 C455 91 439 91 423 94 C406 97 389 104 377 113 Z",
			),
			conureForehead: path(
				"M381 109 C393 90 415 81 437 84 C452 85 464 91 472 102 C451 94 436 93 421 95 C406 96 393 102 381 109 Z",
			),
			cheek: path(
				"M389 139 C406 136 413 123 422 112 C434 102 466 100 478 113 C481 123 473 143 459 151 C441 162 423 154 407 159 C399 160 389 158 381 155 C387 152 390 147 389 139 Z",
			),
			throat: path(
				"M395 146 C411 151 425 149 436 143 C445 139 458 136 472 135 C466 148 459 154 442 157 C427 159 413 157 401 162 L379 166 C385 157 390 150 395 146 Z",
			),
			mandible: path("M469 119Q485 109 498 120Q498 140 483 145Q467 145 465 136Z"),
			bill: path(
				"M466 115C470 100 493 106 501 115Q512 126 503 142Q499 150 496 145Q494 135 485 133Q466 132 466 115Z",
			),
			billLight: path("M470 113Q481 102 496 113Q480 111 475 124Q469 120 470 113Z"),
			billShade: path("M480 131Q495 132 504 123Q508 135 499 146L495 142Q492 134 480 131Z"),
			conureMandible: path("M464 131Q474 121 491 124Q492 142 479 145Q465 146 463 137Z"),
			conureBill: path(
				"M468 118Q475 106 489 112Q504 118 498 135Q496 142 488 146Q485 147 486 142Q488 135 479 133Q466 131 468 118Z",
			),
			conureBillLight: path("M470 118Q476 110 490 114Q480 112 474 123Q469 122 470 118Z"),
			conureBillShade: path("M477 132Q490 135 497 126Q498 138 487 145Q488 134 477 132Z"),
		};

		// The feather tips are separate silhouettes so the wrist can open the fan on the downstroke.
		const feather = (tipX, tipY, rootX, rootY, width, curve) => ({
			rootX,
			rootY,
			whole: path(
				`M ${rootX + 4} ${rootY - 8}
       C ${rootX - 40} ${rootY - 14} ${tipX + 32} ${tipY - 8}
         ${tipX + 3} ${tipY - 1}
       Q ${tipX - 2} ${tipY} ${tipX + 2} ${tipY + 4}
       C ${tipX + curve} ${tipY + 16} ${tipX + width + 25} ${tipY + 35}
         ${rootX - 9} ${rootY + 12}
       Q ${rootX + 4} ${rootY + 10} ${rootX + 4} ${rootY - 8} Z`,
			),
			tip: path(
				`M ${tipX - 8} ${tipY - 8}
       L ${tipX + 38} ${tipY - 8}
       Q ${tipX + 21} ${tipY + 3} ${tipX + 38} ${tipY + 24}
       L ${tipX - 8} ${tipY + 24} Z`,
			),
		});
		const feathers = [
			feather(-110, 43, -45, 22, 18, 13),
			feather(-137, 30, -56, 13, 20, 16),
			feather(-157, 12, -67, 0, 17, 16),
			feather(-174, -12, -78, -15, 16, 16),
			feather(-181, -41, -91, -30, 17, 14),
			feather(-184, -75, -103, -49, 17, 13),
			feather(-173, -110, -110, -65, 18, 12),
		];

		const wing = {
			silhouette: path(
				"M18 7 C12 -21 -26 -27 -55 -47 C-84 -66 -111 -100 -165 -111 C-172 -111 -175 -110 -171 -106 C-147 -76 -147 -51 -132 -20 C-118 14 -100 27 -59 35 C-28 41 6 28 18 7 Z",
			),
			secondary: path(
				"M13 4 C-2 1 -20 -2 -37 -8 C-68 -18 -90 -48 -121 -66 C-138 -75 -152 -85 -164 -97 C-152 -66 -142 -38 -127 -12 C-111 16 -91 29 -60 32 C-27 37 6 25 13 4 Z",
			),
			lowerCovert: path(
				"M12 6 C-13 2 -37 -4 -59 -22 C-82 -41 -97 -63 -125 -73 C-120 -64 -113 -54 -108 -47 C-121 -52 -131 -53 -140 -55 C-134 -41 -127 -32 -119 -28 C-131 -31 -139 -31 -145 -30 C-138 -20 -127 -12 -115 -6 C-127 -8 -133 -7 -139 -6 C-130 5 -119 11 -104 15 C-115 16 -120 19 -122 20 C-107 30 -90 32 -74 30 C-50 40 -6 28 12 6 Z",
			),
			upperCovert: path(
				"M18 6 C16 -14 -15 -28 -44 -43 C-77 -62 -102 -91 -145 -103 C-138 -88 -121 -72 -103 -61 C-94 -51 -90 -42 -77 -32 C-69 -25 -60 -20 -53 -18 C-50 -11 -40 -5 -29 -2 C-21 6 0 11 18 6 Z",
			),
			leading: path(
				"M17 4 C10 -19 -24 -25 -52 -44 C-86 -66 -111 -94 -150 -105 C-121 -101 -98 -84 -83 -72 C-69 -63 -56 -53 -41 -45 C-11 -27 14 -22 17 4 Z",
			),
			shoulder: path(
				"M22 5 C24 -10 3 -19 -19 -21 C-37 -23 -55 -32 -68 -40 C-66 -27 -55 -18 -44 -13 C-52 -15 -58 -16 -62 -15 C-51 -5 -39 0 -27 1 C-31 3 -34 5 -35 7 C-17 15 5 16 22 5 Z",
			),
		};

		function drawWing(ctx, bird, near, sweep, extension) {
			const span = near ? 1.01 + 0.11 * sweep : 0.81;
			const project = near ? sweep : sweep * 0.82 + 0.22;
			const depth = near ? 0.09 + 0.12 * sweep : -0.1;
			// An oblique camera keeps the two wings readable when both are edge-on.
			ctx.save();
			ctx.translate(near ? 349 : 347, near ? 176 : 158);
			ctx.transform(span, depth, 0.18 - 0.25 * extension, project, 0, 0);
			paint(ctx, wing.silhouette, near ? bird.midwing[0] : bird.far[0]);
			for (let i = 0; i < feathers.length; i++) {
				const quill = feathers[i];
				ctx.save();
				ctx.translate(quill.rootX, quill.rootY);
				ctx.rotate((i - 3) * extension * 0.044);
				ctx.translate(-quill.rootX, -quill.rootY);
				paint(ctx, quill.whole, near ? bird.primaries[i] : bird.far[i % 2]);
				if (near) {
					ctx.clip(quill.whole);
					paint(ctx, quill.tip, bird.tips[i]);
				}
				ctx.restore();
			}
			paint(ctx, wing.secondary, near ? bird.midwing[1] : bird.far[1]);
			paint(ctx, wing.lowerCovert, near ? bird.midwing[2] : bird.far[2]);
			paint(ctx, wing.upperCovert, near ? bird.midwing[3] : bird.far[2]);
			paint(ctx, wing.leading, near ? bird.midwing[4] : bird.far[3]);
			paint(ctx, wing.shoulder, near ? bird.shoulder : bird.far[3]);
			ctx.restore();
		}

		const eclectusHead = [
			anatomy.head,
			anatomy.forehead,
			anatomy.mandible,
			anatomy.bill,
			anatomy.billLight,
			anatomy.billShade,
		];
		const conureHead = [
			anatomy.conureHead,
			anatomy.conureForehead,
			anatomy.conureMandible,
			anatomy.conureBill,
			anatomy.conureBillLight,
			anatomy.conureBillShade,
		];

		const tip = path("M495 140Q499 142 504 138Q502 146 498 147Q496 146 495 140Z");
		function head(ctx, bird, raspberry, angle, blink, t, flow, lift) {
			ctx.save();
			ctx.translate(400, 152);
			ctx.rotate(angle);
			ctx.translate(-400, -152);
			const shape = raspberry ? eclectusHead : conureHead;
			paint(ctx, shape[0], bird.crown);
			paint(ctx, shape[1], bird.light);
			paint(ctx, anatomy.cheek, bird.cheek);
			paint(ctx, anatomy.throat, bird.throat);
			paint(ctx, shape[2], bird.beak[3]);
			if (raspberry) {
				ctx.save();
				ctx.translate(491, 138);
				ctx.rotate(0.4 + 0.095 * flow * Math.sin(5.3 * t - 0.7) + 0.2 * lift);
				ctx.scale(1.06, 1.12);
				paper(ctx, tools(ctx), t, flow, true);
				ctx.restore();
			}
			paint(ctx, shape[3], bird.beak[0]);
			paint(ctx, shape[4], bird.beak[1]);
			paint(ctx, shape[5], bird.beak[2]);
			if (raspberry) paint(ctx, tip, "#E8B24E");
			oval(ctx, 478, 117.4, 2.05, 1.1, 0.26, bird.beak[2]);
			const x = raspberry ? 444 : 443;
			const y = raspberry ? 107 : 110;
			oval(ctx, x, y, raspberry ? 7.4 : 10.5, raspberry ? 7.4 : 9.7, -0.14, bird.eyeRing);
			oval(ctx, x + 0.55, y + 0.27, 6.25, 6.22 * blink, -0.15, bird.iris);
			if (blink > 0.22) {
				oval(ctx, x + 1.48, y + 0.13, 4.47, 4.85 * blink, -0.15, bird.pupil);
				oval(ctx, x - 0.38, y - 2.7 * blink, 1.74, 1.4 * blink, -0.18, "#fff4df");
			}
			ctx.restore();
		}

		const tau = Math.PI * 2;
		const smooth = (value) => {
			const u = Math.min(1, Math.max(0, value));
			return u * u * (3 - 2 * u);
		};

		window.drawFlight = (ctx, state) => {
			const species = state.bird;
			const bird = bodies[species] || bodies.raspberry;
			const eclectus = bird === bodies.raspberry;
			const pineapple = bird === bodies.kumquat;
			// Phase integrates the speech envelope, so syllables can quicken the wingbeat
			// without jumping from one point in the stroke to another.
			const t = state.reduced ? 0 : 0.59 * state.t + 0.33 * state.stride;
			const lift = state.reduced ? 0 : state.jump;
			const nudge = state.reduced ? 0 : state.kick;
			const cycle = (t / bird.burst) % 1;
			const activity = 1 - smooth((cycle - 0.54) / 0.23) + smooth((cycle - 0.88) / 0.12);
			const phase = t * bird.cadence * tau + 0.74;
			const flap = Math.sin(phase + 0.24 * Math.cos(phase));
			const extended = 0.33 + 0.64 * activity * (0.5 + 0.5 * Math.cos(phase - 0.92));
			const sweep = 0.26 + activity * (0.885 * flap - 0.145 * flap * flap);
			const heave = 4.3 * Math.sin(phase - 0.92) * activity + 2.6 * Math.sin(t * 1.9);
			const tilt = bird.tilt + 0.033 * Math.sin(phase - 1.13) * activity;
			const tailAngle = 0.031 * Math.sin(phase - 1.75) * activity - tilt * 0.7;
			const drift = 5.5 * Math.sin(t * 1.24);
			const blinkPosition = (t + (eclectus ? 0 : 1)) % 4.9;
			const lid = 1 - 0.94 * Math.max(0, 1 - Math.abs(blinkPosition - 4.62) / 0.075);

			ctx.save();
			ctx.translate(307 + drift + 6 * nudge, 185 + heave - 12 * lift);
			ctx.rotate(tilt - 0.034 * lift + 0.02 * nudge);
			ctx.scale(bird.scale, bird.scale);
			ctx.translate(-298, -175);

			drawWing(ctx, bird, false, sweep, extended);

			ctx.save();
			ctx.translate(279, 223);
			ctx.rotate(tailAngle + 0.068 * lift);
			ctx.translate(-279, -223);
			const tail = eclectus ? tailBroad : tailPointed;
			for (let i = 0; i < tail.length; i++) paint(ctx, tail[i], bird.tail[i]);
			ctx.restore();

			paint(ctx, anatomy.feet, bird.feet[0]);
			paint(ctx, anatomy.toes, bird.feet[1]);
			paint(ctx, anatomy.back, bird.torso);
			paint(ctx, anatomy.rump, bird.mantle);
			paint(ctx, anatomy.breast, bird.chest);
			paint(ctx, anatomy.belly, bird.belly);
			paint(ctx, pineapple ? anatomy.bib : anatomy.collar, bird.collar);
			drawWing(ctx, bird, true, sweep, extended);
			head(ctx, bird, eclectus, -tilt * 0.66, lid, t, state.reduced ? 0 : state.run, lift);

			ctx.restore();
		};
	})();
})();

// Keep the exported reader's rendering API so older controls still work.
window.drawStride = (ctx, state) => {
	const draw = state.scene === "flight" ? window.drawFlight : window.drawPerch;
	draw(ctx, state);
};
