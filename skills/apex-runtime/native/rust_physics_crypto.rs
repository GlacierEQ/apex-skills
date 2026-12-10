use std::env;
use std::f64::consts::PI;
use std::fs;
use std::process;
use std::time::Instant;

const G_CONST: f64 = 6.67430e-11;
const M_SUN: f64 = 1.989e30;
const M_EARTH: f64 = 5.972e24;

const K: [u32; 64] = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

fn sha256(data: &[u8]) -> [u8; 32] {
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
    ];
    let bit_len = (data.len() as u64).wrapping_mul(8);
    let mut msg = data.to_vec();
    msg.push(0x80);
    while (msg.len() % 64) != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bit_len.to_be_bytes());
    for chunk in msg.chunks_exact(64) {
        let mut w = [0u32; 64];
        for i in 0..16 {
            w[i] = u32::from_be_bytes([chunk[4 * i], chunk[4 * i + 1], chunk[4 * i + 2], chunk[4 * i + 3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16].wrapping_add(s0).wrapping_add(w[i - 7]).wrapping_add(s1);
        }
        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh] = h;
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let t1 = hh.wrapping_add(s1).wrapping_add(ch).wrapping_add(K[i]).wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            hh = g; g = f; f = e; e = d.wrapping_add(t1);
            d = c; c = b; b = a; a = t1.wrapping_add(t2);
        }
        let vals = [a, b, c, d, e, f, g, hh];
        for i in 0..8 {
            h[i] = h[i].wrapping_add(vals[i]);
        }
    }
    let mut out = [0u8; 32];
    for i in 0..8 {
        out[4 * i..4 * i + 4].copy_from_slice(&h[i].to_be_bytes());
    }
    out
}

fn to_hex(bytes: &[u8]) -> String {
    let mut s = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        s.push_str(&format!("{:02x}", b));
    }
    s
}

fn fft(a: &mut [(f64, f64)], invert: bool) {
    let n = a.len();
    let mut j = 0usize;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j ^= bit;
        if i < j {
            a.swap(i, j);
        }
    }
    let mut len = 2usize;
    while len <= n {
        let ang = 2.0 * PI / (len as f64) * if invert { -1.0 } else { 1.0 };
        let wlen = (ang.cos(), ang.sin());
        let mut i = 0usize;
        while i < n {
            let mut w = (1.0f64, 0.0f64);
            for k in 0..(len / 2) {
                let u = a[i + k];
                let t = a[i + k + len / 2];
                let v = (t.0 * w.0 - t.1 * w.1, t.0 * w.1 + t.1 * w.0);
                a[i + k] = (u.0 + v.0, u.1 + v.1);
                a[i + k + len / 2] = (u.0 - v.0, u.1 - v.1);
                w = (w.0 * wlen.0 - w.1 * wlen.1, w.0 * wlen.1 + w.1 * wlen.0);
            }
            i += len;
        }
        len <<= 1;
    }
    if invert {
        for x in a.iter_mut() {
            x.0 /= n as f64;
            x.1 /= n as f64;
        }
    }
}

fn total_energy(rx: [f64; 2], ry: [f64; 2], vx: [f64; 2], vy: [f64; 2]) -> f64 {
    let ke = 0.5 * M_SUN * (vx[0] * vx[0] + vy[0] * vy[0])
        + 0.5 * M_EARTH * (vx[1] * vx[1] + vy[1] * vy[1]);
    let dx = rx[1] - rx[0];
    let dy = ry[1] - ry[0];
    let r = (dx * dx + dy * dy).sqrt();
    ke - G_CONST * M_SUN * M_EARTH / r
}

fn accel(rx: [f64; 2], ry: [f64; 2]) -> ([f64; 2], [f64; 2]) {
    let dx = rx[1] - rx[0];
    let dy = ry[1] - ry[0];
    let r2 = dx * dx + dy * dy;
    let f = G_CONST / (r2 * r2.sqrt());
    ([f * M_EARTH * dx, -f * M_SUN * dx], [f * M_EARTH * dy, -f * M_SUN * dy])
}

fn symplectic_orbit(days: usize) -> f64 {
    let theta = 1.0 / (2.0 - 2.0f64.cbrt());
    let (c1, c2) = (theta / 2.0, (1.0 - theta) / 2.0);
    let (d1, d2) = (theta, 1.0 - 2.0 * theta);
    let dt = 86400.0;
    let mut rx = [0.0, 1.496e11];
    let mut ry = [0.0, 0.0];
    let mut vx = [0.0, 0.0];
    let mut vy = [0.0, 29780.0];
    let e0 = total_energy(rx, ry, vx, vy);
    for _ in 0..days {
        for i in 0..2 { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
        let (ax, ay) = accel(rx, ry);
        for i in 0..2 { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for i in 0..2 { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        let (ax, ay) = accel(rx, ry);
        for i in 0..2 { vx[i] += d2 * dt * ax[i]; vy[i] += d2 * dt * ay[i]; }
        for i in 0..2 { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        let (ax, ay) = accel(rx, ry);
        for i in 0..2 { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for i in 0..2 { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
    }
    let e1 = total_energy(rx, ry, vx, vy);
    (e1 - e0).abs() / e0.abs()
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() >= 3 && args[1] == "sha256" {
        let data = match fs::read(&args[2]) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("read error: {}", e);
                process::exit(1);
            }
        };
        let digest = to_hex(&sha256(&data));
        println!("{{\"engine\":\"native_rust\",\"file\":\"{}\",\"bytes\":{},\"sha256\":\"{}\"}}", args[2], data.len(), digest);
        return;
    }
    let days: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(30);
    let t0 = Instant::now();
    let mut a = [(1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)];
    let mut b = [(4.0, 0.0), (5.0, 0.0), (6.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)];
    fft(&mut a, false);
    fft(&mut b, false);
    for i in 0..8 {
        let (ar, ai) = a[i];
        let (br, bi) = b[i];
        a[i] = (ar * br - ai * bi, ar * bi + ai * br);
    }
    fft(&mut a, true);
    let drift = symplectic_orbit(days);
    let sig = to_hex(&sha256(b"APEX_TOWER_OF_BABEL_E0"));
    let elapsed_us = t0.elapsed().as_secs_f64() * 1e6;
    println!(
        "{{\"engine\":\"native_rust\",\"orbit_days\":{},\"fft_convolution\":[{},{},{},{},{}],\"symplectic_orbit_energy_drift\":{:.15e},\"symplectic_conserved\":{},\"sha256_selftest\":\"{}\",\"elapsed_us\":{:.2}}}",
        days,
        a[0].0.round() as i64, a[1].0.round() as i64, a[2].0.round() as i64, a[3].0.round() as i64, a[4].0.round() as i64,
        drift,
        drift < 1e-6,
        sig,
        elapsed_us
    );
    if drift >= 1e-6 {
        process::exit(1);
    }
}
