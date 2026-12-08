// Deterministic code-film stages for the vendored Higgsfield path tracer.
// Python sends a small spec; every frame is rebuilt from the same seed, so a
// render can resume and a retry reproduces the same film.
import { Scene } from "../../vendor/higgsfield-video-engineer/skills/code-based-films/engine/src/scene.mjs";
import * as G from "../../vendor/higgsfield-video-engineer/skills/code-based-films/engine/src/geom.mjs";

export const LOOKS = {
  "paper-diorama": {
    floor: "#241d18", backdrop: "#3a2d24",
    paper: ["#e7d7bf", "#c9a97e", "#8d5f3f", "#5d7f74"], accent: "#e0a04a",
    fog: 0.026, sun: [1.0, 0.78, 0.48], key: 460, rim: 260, exposure: 0.1, roughness: 0.94,
  },
  "editorial-collage": {
    floor: "#d8cdb8", backdrop: "#efe5d2",
    paper: ["#f6efe1", "#1d1a17", "#a8432f", "#6d7f92"], accent: "#a8432f",
    fog: 0.014, sun: [1.0, 0.92, 0.78], key: 520, rim: 120, exposure: 0.2, roughness: 0.98,
  },
  "felt-storybook": {
    floor: "#2a2320", backdrop: "#41322c",
    paper: ["#e8b9a0", "#d98e6a", "#8fa98c", "#e6d3a3"], accent: "#e0b76a",
    fog: 0.03, sun: [1.0, 0.72, 0.55], key: 420, rim: 240, exposure: 0.15, roughness: 1.0,
  },
  "noir-stage": {
    floor: "#171717", backdrop: "#202124",
    paper: ["#b9bec4", "#6f767d", "#34383d", "#e2e4e6"], accent: "#c9a227",
    fog: 0.05, sun: [0.72, 0.8, 1.0], key: 300, rim: 520, exposure: -0.15, roughness: 0.88,
  },
  "product-studio": {
    floor: "#15181b", backdrop: "#1d2227",
    paper: ["#d9d4c8", "#8c9298", "#3d464e", "#b4835a"], accent: "#d8b06a",
    fog: 0.012, sun: [0.65, 0.78, 1.0], key: 620, rim: 640, exposure: 0.0, roughness: 0.72,
  },
};

function hash(text) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function srgb(hex) {
  const value = hex.replace("#", "");
  const parts = [0, 2, 4].map((i) => parseInt(value.slice(i, i + 2), 16) / 255);
  return parts.map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
}

function mix(a, b, t) {
  return a + (b - a) * t;
}

function ease(t) {
  return t * t * (3 - 2 * t);
}

export function setKind(text) {
  const value = String(text || "").toLowerCase();
  if (/\b(sea|ocean|water|harbou?r|lighthouse|coast|beach|wave|ship|boat)\b/.test(value)) return "coast";
  if (/\b(city|street|skyline|building|tower|office|urban|alley|rooftop|window)\b/.test(value)) return "city";
  if (/\b(forest|tree|wood|garden|leaf|leaves|field|meadow|mountain|hill)\b/.test(value)) return "forest";
  if (/\b(product|bottle|perfume|watch|shoe|device|box|package|cup|mug|phone)\b/.test(value)) return "product";
  return "abstract";
}

function addSet(s, kind, paper, accent, look, rand) {
  if (kind === "coast") {
    const water = s.material({
      baseColor: srgb("#3f6b70"), roughness: 0.16, metallic: 0.15, specular: 0.6,
    });
    s.instance(s.mesh(G.box([22, 0.06, 7]), { materials: [water], name: "water" }), {
      position: [0, 0.04, -4.4],
    });
    const tower = s.mesh(G.cylinder(0.58, 3.6, { segments: 10, radiusTop: 0.38 }), {
      materials: [paper[0]], name: "lighthouse",
    });
    s.instance(tower, { position: [-0.9, 1.8, -2.4] });
    const gallery = s.mesh(G.cylinder(0.62, 0.18, { segments: 12 }), {
      materials: [paper[3]], name: "gallery",
    });
    s.instance(gallery, { position: [-0.9, 3.68, -2.4] });
    const lamp = s.mesh(G.sphere(0.24, { segments: 16, rings: 10 }), {
      materials: [s.material({
        baseColor: srgb(look.accent), emission: look.sun, emissionStrength: 8, roughness: 1,
      })],
      name: "lamp",
    });
    s.instance(lamp, { position: [-0.9, 3.95, -2.4] });
    const beam = s.mesh(G.cylinder(0.05, 2.4, { segments: 8, radiusTop: 0.9 }), {
      materials: [s.material({
        baseColor: srgb(look.accent), emission: look.sun, emissionStrength: 1.4,
        roughness: 1, transmission: 0.4,
      })],
      name: "beam",
    });
    s.instance(beam, {
      position: [-0.9, 3.95, -1.2], rotation: [90, 0, 0], scale: [1, 1, 1],
    });
    for (let i = 0; i < 4; i++) {
      const rock = s.mesh(G.sphere(0.4 + rand() * 0.35, { segments: 16, rings: 10 }), {
        materials: [paper[2]], name: `rock-${i}`,
      });
      s.instance(rock, {
        position: [-3.5 + rand() * 7, 0.1, -1.2 + rand() * 1.4], scale: [1.3, 0.7, 1],
      });
    }
    return;
  }

  if (kind === "city") {
    for (let i = 0; i < 7; i++) {
      const height = 1.4 + rand() * 3.4;
      const building = s.mesh(G.box([0.9 + rand() * 0.6, height, 0.9 + rand() * 0.6]), {
        materials: [paper[i % 2 ? 1 : 3]], name: `building-${i}`,
      });
      s.instance(building, {
        position: [-5.4 + i * 1.65, height / 2, -2.2 - rand() * 2.8],
      });
      if (i % 2 === 0) {
        const window = s.mesh(G.box([0.12, 0.2, 0.02]), {
          materials: [s.material({
            baseColor: srgb(look.accent), emission: look.sun, emissionStrength: 5, roughness: 1,
          })],
          name: `window-${i}`,
        });
        for (let row = 0; row < 3; row++) {
          s.instance(window, { position: [-5.4 + i * 1.65, 0.9 + row * 0.8, -1.72 - rand() * 2.8] });
        }
      }
    }
    return;
  }

  if (kind === "forest") {
    for (let i = 0; i < 6; i++) {
      const x = -4.8 + i * 1.8 + rand() * 0.4;
      const z = -1.8 - rand() * 3.2;
      const height = 1.6 + rand() * 1.6;
      const trunk = s.mesh(G.cylinder(0.1, height, { segments: 8 }), {
        materials: [paper[2]], name: `trunk-${i}`,
      });
      s.instance(trunk, { position: [x, height / 2, z] });
      const crown = s.mesh(G.sphere(0.65 + rand() * 0.4, { segments: 20, rings: 12 }), {
        materials: [paper[i % 2 ? 3 : 3]], name: `crown-${i}`,
      });
      s.instance(crown, { position: [x, height + 0.35, z], scale: [1, 1.15, 1] });
    }
    return;
  }

  if (kind === "product") {
    const pedestal = s.mesh(G.cylinder(0.95, 0.55, { segments: 32 }), {
      materials: [paper[0]], name: "pedestal",
    });
    s.instance(pedestal, { position: [0, 0.28, -0.6] });
    const glass = s.material({
      baseColor: srgb(paper[3]), roughness: 0.08, transmission: 0.85, ior: 1.45,
    });
    const body = s.mesh(G.cylinder(0.42, 1.25, { segments: 32, radiusTop: 0.3 }), {
      materials: [glass], name: "product",
    });
    s.instance(body, { position: [0, 1.18, -0.6] });
    const ring = s.mesh(G.torus(0.5, 0.06, { segments: 48, sides: 18 }), {
      materials: [accent], name: "ring",
    });
    s.instance(ring, { position: [0, 0.56, -0.6], rotation: [90, 0, 0] });
    return;
  }

  // Abstract set: cut-paper architecture that reads as a deliberate stage.
  const base = 1.05 + rand() * 0.5;
  const towerHeight = 2.2 + rand() * 1.6;
  const tower = s.mesh(G.cylinder(base * 0.42, towerHeight, { segments: 8 }), {
    materials: [paper[0]], name: "tower",
  });
  s.instance(tower, { position: [-0.4 + rand() * 0.8, towerHeight / 2, -1.4] });
  const slab = s.mesh(G.box([2.3 + rand(), 0.22, 1.3]), { materials: [paper[3]], name: "slab" });
  s.instance(slab, { position: [0.2, 0.18, 0.5], rotation: [0, (rand() - 0.5) * 14, 0] });
  const cutout = s.mesh(G.box([1.35, 1.7, 0.11]), { materials: [paper[1]], name: "cutout" });
  s.instance(cutout, {
    position: [1.55 + rand() * 0.6, 0.9, -1.9], rotation: [0, -12 + rand() * 22, 3],
  });
  const archLeft = s.mesh(G.box([0.22, 1.9, 0.16]), { materials: [accent], name: "arch-left" });
  s.instance(archLeft, { position: [-2.15, 0.95, -2.2] });
  const archTop = s.mesh(G.box([1.02, 0.22, 0.16]), { materials: [accent], name: "arch-top" });
  s.instance(archTop, { position: [-1.64, 1.9, -2.2] });
}

function addStage(s, look, palette, rand, shot) {
  const paper = palette.paper.map((color) =>
    s.material({ baseColor: srgb(color), roughness: look.roughness, specular: 0.2 }),
  );
  const accent = s.material({
    baseColor: srgb(look.accent), roughness: 0.7, emission: srgb(look.accent), emissionStrength: 0.08,
  });
  const floor = s.material({ baseColor: srgb(look.floor), roughness: 0.97, specular: 0.08 });
  const wall = s.material({ baseColor: srgb(look.backdrop), roughness: 0.95, specular: 0.05 });

  s.instance(s.mesh(G.plane([34, 34], { uvScale: 2.4 }), { materials: [floor], name: "ground" }), {
    position: [0, 0, 0],
  });
  s.instance(s.mesh(G.box([34, 15, 0.4]), { materials: [wall], name: "backdrop" }), {
    position: [0, 6.5, -9.5],
  });

  const sunDisc = s.mesh(G.sphere(1.35, { segments: 36, rings: 18 }), {
    materials: [s.material({
      baseColor: srgb(look.accent), emission: look.sun, emissionStrength: 7, roughness: 1,
    })],
    name: "sun",
  });
  s.instance(sunDisc, { position: [3.1 + rand() * 0.5, 4.0, -8.2] });

  for (let i = 0; i < 3; i++) {
    const hill = s.mesh(G.sphere(1, { segments: 32, rings: 16 }), {
      materials: [paper[(i + 1) % paper.length]], name: `hill-${i}`,
    });
    s.instance(hill, {
      position: [(i - 1) * 4.6 + rand() * 1.2, 0.1, -5.2 - i * 1.1],
      scale: [4.8, 1.15 + rand() * 0.5, 2.3],
    });
  }

  addSet(s, setKind(shot.text), paper, accent, look, rand);

  const scrap = s.mesh(G.box([0.62, 0.05, 0.42]), { materials: [paper[2]], name: "scrap" });
  for (let i = 0; i < 5; i++) {
    s.instance(scrap, {
      position: [-3.2 + rand() * 6.4, 0.35 + rand() * 1.8, 1.4 + rand() * 2.2],
      rotation: [rand() * 40 - 20, rand() * 360, rand() * 40 - 20],
      scale: 0.55 + rand() * 0.75,
    });
  }

  const dust = s.mesh(G.sphere(0.045, { segments: 10, rings: 6 }), {
    materials: [s.material({
      baseColor: srgb(look.paper[0]), emission: look.sun, emissionStrength: 1.2, roughness: 1,
    })],
    name: "dust",
  });
  for (let i = 0; i < 10; i++) {
    s.instance(dust, {
      position: [-4.5 + rand() * 9, 0.4 + rand() * 3.4, -3 + rand() * 5.5],
      scale: 0.5 + rand() * 1.4,
    });
  }
}

function cameraMove(shotIndex, frame, frames) {
  const t = ease(frames <= 1 ? 0 : frame / (frames - 1));
  const variants = [
    { from: [0.0, 1.9, 7.4], to: [0.0, 1.45, 5.3], target: [0, 1.35, -1.4] },
    { from: [2.3, 1.65, 6.2], to: [-2.1, 1.5, 6.0], target: [0, 1.3, -1.4] },
    { from: [3.4, 1.8, 5.1], to: [2.6, 1.55, 5.8], target: [-0.2, 1.4, -1.2] },
    { from: [-2.6, 1.1, 6.0], to: [-1.4, 2.5, 5.4], target: [0.2, 1.5, -1.3] },
    { from: [0.2, 1.5, 4.9], to: [0.0, 1.7, 6.6], target: [0, 1.3, -1.5] },
  ];
  const move = variants[shotIndex % variants.length];
  const drift = Math.sin(frame * 0.45) * 0.012;
  return {
    position: [
      mix(move.from[0], move.to[0], t) + drift,
      mix(move.from[1], move.to[1], t) + drift * 0.5,
      mix(move.from[2], move.to[2], t),
    ],
    target: move.target,
  };
}

export function sceneFor(spec, shot, frame, frames) {
  const look = LOOKS[spec.look] || LOOKS["paper-diorama"];
  const palette = { paper: spec.palette && spec.palette.length ? spec.palette : look.paper };
  const rand = rng(hash(`${shot.text}|${shot.index}|${spec.seed}`));
  const s = new Scene({
    width: spec.width, height: spec.height, spp: spec.spp, maxBounces: 5,
    post: { tonemap: "agx", exposure: look.exposure },
  });
  s.env({
    type: "sky",
    sun: { direction: [-0.35, 0.72, 0.42], irradiance: 2.2, angle: 2.5 },
    intensity: 0.45,
  });
  s.fog({ density: look.fog, albedo: srgb(look.backdrop), g: 0.22 });
  addStage(s, look, palette, rand, shot);

  const camera = cameraMove(shot.index - 1, frame, frames);
  const focus = Math.hypot(
    camera.position[0] - camera.target[0],
    camera.position[1] - camera.target[1],
    camera.position[2] - camera.target[2],
  );
  s.camera({
    position: camera.position, target: camera.target, focalLength: 42, fstop: 3.2,
    focusDistance: focus, motion: { position: camera.position, target: camera.target },
  });
  s.light({
    type: "rect", position: [4.6, 6.2, 3.4], target: [0, 1.5, -1.2],
    size: [3.2, 2.0], intensity: look.key, spread: 65, spreadSoftness: 25,
  });
  s.light({
    type: "rect", position: [-4.2, 3.1, -3.8], target: [0, 1.4, -0.8],
    size: [2.0, 1.2], intensity: look.rim, spread: 50,
  });
  return s;
}
