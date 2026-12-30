// A magnifying glass over the demo recording, shown while the pointer is on it.
// The video is drawn through a WebGL shader; without WebGL the plain video stays.

const VERTEX = `#version 300 es
void main() {
  vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(corner * 2.0 - 1.0, 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;

uniform sampler2D uVideo;
uniform vec2 uSize;
uniform vec2 uLens;
uniform float uRadius;
out vec4 color;

const float ZOOM = 1.9;

vec3 video(vec2 pixel) {
  vec2 uv = pixel / uSize;
  return texture(uVideo, vec2(uv.x, 1.0 - uv.y)).rgb;
}

void main() {
  vec2 pixel = gl_FragCoord.xy;
  vec2 offset = (pixel - uLens) / uRadius;
  float r = length(offset);

  // Soft shadow around the glass
  float shadow = smoothstep(1.18, 0.98, length(offset + vec2(0.0, 0.05)));
  vec3 outside = video(pixel) * (1.0 - 0.45 * shadow);

  // Flat magnification in the middle, bending sharply near the rim
  float bend = mix(1.0 / ZOOM, 1.0, pow(min(r, 1.0), 9.0));
  float split = 0.012 * pow(min(r, 1.0), 5.0);
  vec2 ray = offset * uRadius;
  vec3 inside = vec3(
    video(uLens + ray * (bend - split)).r,
    video(uLens + ray * bend).g,
    video(uLens + ray * (bend + split)).b
  );

  // Light on the rim, strongest at the top left
  float rim = smoothstep(0.93, 0.985, r) * smoothstep(1.0, 0.985, r);
  float light = 0.35 + 0.65 * max(dot(normalize(offset + 1e-5), normalize(vec2(-0.6, 0.8))), 0.0);
  inside += rim * light * 0.8;

  float pixelWidth = 1.5 / uRadius;
  color = vec4(mix(inside, outside, smoothstep(1.0 - pixelWidth, 1.0, r)), 1.0);
}`;

function createProgram(gl) {
  const program = gl.createProgram();
  for (const [type, source] of [
    [gl.VERTEX_SHADER, VERTEX],
    [gl.FRAGMENT_SHADER, FRAGMENT],
  ]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null;
}

function setUpLens(figure) {
  const stage = figure.querySelector("[data-lens-stage]");
  const video = stage.querySelector("video");
  const canvas = stage.querySelector("canvas");
  const toggle = figure.querySelector("[data-lens-toggle]");

  const gl = canvas.getContext("webgl2", { alpha: false });
  const program = gl && createProgram(gl);
  if (!program) return;

  gl.useProgram(program);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const uniform = (name) => gl.getUniformLocation(program, name);
  const uSize = uniform("uSize");
  const uLens = uniform("uLens");
  const uRadius = uniform("uRadius");

  const stillness = window.matchMedia("(prefers-reduced-motion: reduce)");
  const target = { x: 0.93, y: 0.075, size: 0 }; // over the code, hidden until needed
  const lens = { ...target };
  let visible = false;
  let wantsToPlay = !stillness.matches;
  let frame = 0;

  // Until the video has a frame, draw its poster
  const poster = new Image();
  poster.src = video.poster;

  function draw() {
    frame = 0;
    const source = video.readyState >= 2 ? video : poster.complete && poster.naturalWidth ? poster : null;
    if (!source) return;

    const follow = stillness.matches ? 1 : 0.18;
    lens.x += (target.x - lens.x) * follow;
    lens.y += (target.y - lens.y) * follow;
    lens.size += (target.size - lens.size) * follow;

    const { width, height } = canvas;
    gl.viewport(0, 0, width, height);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, source);
    gl.uniform2f(uSize, width, height);
    gl.uniform2f(uLens, lens.x * width, (1 - lens.y) * height);
    const radius = Math.max(width * 0.13, Math.min(width * 0.24, 90 * devicePixelRatio));
    gl.uniform1f(uRadius, Math.max(radius * lens.size, 0.001));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    canvas.hidden = false;
    video.controls = false;
    figure.classList.add("has-lens");

    const moving =
      Math.abs(target.x - lens.x) + Math.abs(target.y - lens.y) + Math.abs(target.size - lens.size) > 0.0005;
    if (!moving) lens.size = target.size;
    if (visible && (moving || !video.paused)) requestDraw();
  }

  function requestDraw() {
    if (!frame) frame = requestAnimationFrame(draw);
  }

  function moveTo(x, y) {
    target.x = Math.min(1, Math.max(0, x));
    target.y = Math.min(1, Math.max(0, y));
    requestDraw();
  }

  function show() {
    target.size = 1;
    requestDraw();
  }

  function hide() {
    target.size = 0;
    requestDraw();
  }

  async function updatePlayback() {
    if (visible && wantsToPlay) {
      try {
        await video.play();
      } catch {
        // Browser refused to autoplay, or the video scrolled away again
        if (visible) wantsToPlay = false;
      }
    } else {
      video.pause();
    }
    toggle.textContent = wantsToPlay ? "Pause" : "Play";
    requestDraw();
  }

  function followPointer(event) {
    const box = stage.getBoundingClientRect();
    moveTo((event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height);
    if (target.size === 0) {
      // Appear under the pointer instead of sliding in from the last position
      lens.x = target.x;
      lens.y = target.y;
    }
    show();
  }

  stage.addEventListener("pointerenter", followPointer);
  stage.addEventListener("pointermove", followPointer);
  stage.addEventListener("pointerleave", hide);
  stage.addEventListener("pointercancel", hide);
  stage.addEventListener("focus", () => {
    if (stage.matches(":focus-visible")) show();
  });
  stage.addEventListener("blur", hide);

  stage.tabIndex = 0;
  stage.setAttribute("role", "group");
  stage.setAttribute("aria-label", "TDX IDE demo. Use the arrow keys to move the magnifying glass.");
  stage.addEventListener("keydown", (event) => {
    const step = {
      ArrowLeft: [-0.04, 0],
      ArrowRight: [0.04, 0],
      ArrowUp: [0, -0.06],
      ArrowDown: [0, 0.06],
    }[event.key];
    if (!step) return;
    event.preventDefault();
    show();
    moveTo(target.x + step[0], target.y + step[1]);
  });

  toggle.addEventListener("click", () => {
    wantsToPlay = !wantsToPlay;
    updatePlayback();
  });

  new ResizeObserver(() => {
    const scale = Math.min(devicePixelRatio, 2);
    canvas.width = Math.round(stage.clientWidth * scale);
    canvas.height = Math.round(stage.clientHeight * scale);
    requestDraw();
  }).observe(stage);

  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    updatePlayback();
  }).observe(stage);

  poster.addEventListener("load", requestDraw);
  video.addEventListener("loadeddata", requestDraw);
}

document.querySelectorAll("[data-lens]").forEach(setUpLens);