// A flat UI surface in the scene: widgets drawn on a canvas, hit-tested by UV.
import * as THREE from 'three';

const UI = "'Atkinson Hyperlegible Next', system-ui, sans-serif";
const C = { bg: '#20222b', line: '#383b48', key: '#2d303c', hover: '#454a5c', on: '#e0a868', onInk: '#22180c', ink: '#ece8df', soft: '#a5a3a0' };

export function roundedPlane(w, h, r) {
  const s = new THREE.Shape();
  const x = -w / 2;
  const y = -h / 2;
  s.moveTo(x + r, y).lineTo(x + w - r, y).quadraticCurveTo(x + w, y, x + w, y + r)
    .lineTo(x + w, y + h - r).quadraticCurveTo(x + w, y + h, x + w - r, y + h)
    .lineTo(x + r, y + h).quadraticCurveTo(x, y + h, x, y + h - r)
    .lineTo(x, y + r).quadraticCurveTo(x, y, x + r, y);
  const g = new THREE.ShapeGeometry(s, 10);
  const pos = g.attributes.position;
  for (let i = 0; i < pos.count; i++) g.attributes.uv.setXY(i, pos.getX(i) / w + 0.5, pos.getY(i) / h + 0.5);
  return g;
}

export function canvasTexture(renderer, canvas) {
  const t = new THREE.CanvasTexture(canvas);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}

const PX = 1300; // canvas pixels per metre

export class Panel {
  /** @param {() => object[]} widgets returns the current widgets, in canvas pixels */
  constructor(renderer, w, h, widgets) {
    this.widgets = widgets;
    this.canvas = document.createElement('canvas');
    this.canvas.width = Math.round(w * PX);
    this.canvas.height = Math.round(h * PX);
    this.ctx = this.canvas.getContext('2d');
    this.texture = canvasTexture(renderer, this.canvas);
    this.mesh = new THREE.Mesh(roundedPlane(w, h, 0.025), new THREE.MeshBasicMaterial({ map: this.texture }));
    this.mesh.userData.panel = this;
    this.hover = null;
    this.list = [];
  }

  get visible() { return this.mesh.visible; }

  at(uv) {
    const x = uv.x * this.canvas.width;
    const y = (1 - uv.y) * this.canvas.height;
    return this.list.find((b) => b.act && x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) ?? null;
  }

  setHover(widget) {
    const key = widget?.id ?? null;
    if (key === this.hover) return false;
    this.hover = key;
    this.draw();
    return true;
  }

  draw() {
    const { ctx, canvas } = this;
    this.list = this.widgets(canvas.width, canvas.height);
    ctx.fillStyle = C.bg;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.textBaseline = 'middle';
    for (const b of this.list) {
      const hot = b.act && b.id === this.hover;
      if (b.act) {
        ctx.fillStyle = b.on ? C.on : hot ? C.hover : b.quiet ? C.bg : C.key;
        ctx.beginPath();
        ctx.roundRect(b.x, b.y, b.w, b.h, 18);
        ctx.fill();
        if (hot && b.on) { ctx.strokeStyle = C.ink; ctx.lineWidth = 4; ctx.stroke(); }
      }
      if (b.image?.complete && b.image.naturalWidth) {
        const inset = 8;
        const cap = 56;
        ctx.drawImage(b.image, b.x + inset, b.y + inset, b.w - inset * 2, b.h - cap - inset);
      }
      if (b.swatch) {
        ctx.fillStyle = b.swatch;
        ctx.strokeStyle = C.soft;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(b.x + b.w / 2, b.y + b.h / 2, 24, 0, 7);
        ctx.fill();
        ctx.stroke();
      }
      const size = b.size ?? 38;
      ctx.font = `${b.bold ? 700 : 400} ${size}px ${b.face ?? UI}`;
      ctx.fillStyle = b.on ? C.onInk : b.soft ? C.soft : C.ink;
      ctx.textAlign = b.align ?? 'center';
      const pad = b.pad ?? 24;
      const x = b.align === 'left' ? b.x + pad : b.align === 'right' ? b.x + b.w - pad : b.x + b.w / 2;
      let text = String(b.label ?? '');
      const max = b.w - (b.align ? pad * 2 : 12) - (b.note ? 110 : 0);
      if (ctx.measureText(text).width > max) {
        while (text && ctx.measureText(`${text}…`).width > max) text = text.slice(0, -1);
        text = `${text.trimEnd()}…`;
      }
      ctx.fillText(text, x, b.image ? b.y + b.h - 28 : b.y + b.h / 2 + size * 0.05);
      if (b.note) {
        ctx.textAlign = 'right';
        ctx.font = `400 ${size * 0.85}px ${UI}`;
        if (!b.on) ctx.fillStyle = C.soft;
        ctx.fillText(b.note, b.x + b.w - pad, b.y + b.h / 2 + 2);
      }
    }
    this.texture.needsUpdate = true;
  }
}
