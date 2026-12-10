import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

interface WasmExports {
  symplectic_orbit_drift: (days: number) => number;
  bounded_add: (a: number, b: number) => number;
}

function fftRadix2(re: Float64Array, im: Float64Array, invert: boolean): void {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; (j & bit) !== 0; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = ((2 * Math.PI) / len) * (invert ? -1 : 1);
    const wlenRe = Math.cos(ang);
    const wlenIm = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let wRe = 1;
      let wIm = 0;
      for (let j = 0; j < len / 2; j++) {
        const uRe = re[i + j];
        const uIm = im[i + j];
        const tRe = re[i + j + len / 2];
        const tIm = im[i + j + len / 2];
        const vRe = tRe * wRe - tIm * wIm;
        const vIm = tRe * wIm + tIm * wRe;
        re[i + j] = uRe + vRe;
        im[i + j] = uIm + vIm;
        re[i + j + len / 2] = uRe - vRe;
        im[i + j + len / 2] = uIm - vIm;
        const nextRe = wRe * wlenRe - wIm * wlenIm;
        const nextIm = wRe * wlenIm + wIm * wlenRe;
        wRe = nextRe;
        wIm = nextIm;
      }
    }
  }
  if (invert) {
    for (let i = 0; i < n; i++) {
      re[i] /= n;
      im[i] /= n;
    }
  }
}

async function main(): Promise<void> {
  const days = Number(process.argv[2] ?? "30") || 30;
  const here = dirname(fileURLToPath(import.meta.url));
  const wasmBytes = readFileSync(join(here, "apex_kernel.wasm"));
  const t0 = performance.now();
  const { instance } = await WebAssembly.instantiate(wasmBytes, {});
  const exports = instance.exports as unknown as WasmExports;

  const drift = exports.symplectic_orbit_drift(days);
  const sandboxSum = exports.bounded_add(17, 25);

  const aRe = Float64Array.from([1, 2, 3, 0, 0, 0, 0, 0]);
  const aIm = new Float64Array(8);
  const bRe = Float64Array.from([4, 5, 6, 0, 0, 0, 0, 0]);
  const bIm = new Float64Array(8);
  fftRadix2(aRe, aIm, false);
  fftRadix2(bRe, bIm, false);
  for (let i = 0; i < 8; i++) {
    const r = aRe[i] * bRe[i] - aIm[i] * bIm[i];
    const im = aRe[i] * bIm[i] + aIm[i] * bRe[i];
    aRe[i] = r;
    aIm[i] = im;
  }
  fftRadix2(aRe, aIm, true);
  const conv = Array.from(aRe.slice(0, 5), (x) => Math.round(x));
  const sig = createHash("sha256").update("APEX_TOWER_OF_BABEL_E0", "utf8").digest("hex");
  const elapsedUs = (performance.now() - t0) * 1000;

  console.log(
    JSON.stringify({
      engine: "typescript_wasm",
      orbit_days: days,
      wasm_bytes: wasmBytes.byteLength,
      wasm_bounded_add_17_25: sandboxSum,
      fft_convolution: conv,
      symplectic_orbit_energy_drift: drift,
      symplectic_conserved: drift < 1e-6,
      sha256_selftest: sig,
      elapsed_us: Number(elapsedUs.toFixed(2)),
    })
  );
  if (drift >= 1e-6 || sandboxSum !== 42) process.exit(1);
}

main();
