const std = @import("std");
const math = std.math;
const Sha256 = std.crypto.hash.sha2.Sha256;

const G_CONST: f64 = 6.67430e-11;
const M_SUN: f64 = 1.989e30;
const M_EARTH: f64 = 5.972e24;

const Cpx = struct { re: f64, im: f64 };

fn fftRadix2(a: []Cpx, invert: bool) void {
    const n = a.len;
    var j: usize = 0;
    var i: usize = 1;
    while (i < n) : (i += 1) {
        var bit: usize = n >> 1;
        while ((j & bit) != 0) : (bit >>= 1) {
            j ^= bit;
        }
        j ^= bit;
        if (i < j) {
            const tmp = a[i];
            a[i] = a[j];
            a[j] = tmp;
        }
    }
    var len: usize = 2;
    while (len <= n) : (len <<= 1) {
        const sign: f64 = if (invert) -1.0 else 1.0;
        const ang = 2.0 * math.pi / @as(f64, @floatFromInt(len)) * sign;
        const wlen = Cpx{ .re = @cos(ang), .im = @sin(ang) };
        var start: usize = 0;
        while (start < n) : (start += len) {
            var w = Cpx{ .re = 1.0, .im = 0.0 };
            var k: usize = 0;
            while (k < len / 2) : (k += 1) {
                const u = a[start + k];
                const t = a[start + k + len / 2];
                const v = Cpx{
                    .re = t.re * w.re - t.im * w.im,
                    .im = t.re * w.im + t.im * w.re,
                };
                a[start + k] = Cpx{ .re = u.re + v.re, .im = u.im + v.im };
                a[start + k + len / 2] = Cpx{ .re = u.re - v.re, .im = u.im - v.im };
                w = Cpx{
                    .re = w.re * wlen.re - w.im * wlen.im,
                    .im = w.re * wlen.im + w.im * wlen.re,
                };
            }
        }
    }
    if (invert) {
        const nf: f64 = @floatFromInt(n);
        for (a) |*x| {
            x.re /= nf;
            x.im /= nf;
        }
    }
}

fn totalEnergy(rx: [2]f64, ry: [2]f64, vx: [2]f64, vy: [2]f64) f64 {
    const ke = 0.5 * M_SUN * (vx[0] * vx[0] + vy[0] * vy[0]) +
        0.5 * M_EARTH * (vx[1] * vx[1] + vy[1] * vy[1]);
    const dx = rx[1] - rx[0];
    const dy = ry[1] - ry[0];
    const r = @sqrt(dx * dx + dy * dy);
    return ke - G_CONST * M_SUN * M_EARTH / r;
}

fn computeAccel(rx: [2]f64, ry: [2]f64, ax: *[2]f64, ay: *[2]f64) void {
    const dx = rx[1] - rx[0];
    const dy = ry[1] - ry[0];
    const r2 = dx * dx + dy * dy;
    const f = G_CONST / (r2 * @sqrt(r2));
    ax[0] = f * M_EARTH * dx;
    ay[0] = f * M_EARTH * dy;
    ax[1] = -f * M_SUN * dx;
    ay[1] = -f * M_SUN * dy;
}

fn symplecticOrbit(days: usize) f64 {
    const theta = 1.0 / (2.0 - math.cbrt(@as(f64, 2.0)));
    const c1 = theta / 2.0;
    const c2 = (1.0 - theta) / 2.0;
    const d1 = theta;
    const d2 = 1.0 - 2.0 * theta;
    const dt: f64 = 86400.0;
    var rx = [2]f64{ 0.0, 1.496e11 };
    var ry = [2]f64{ 0.0, 0.0 };
    var vx = [2]f64{ 0.0, 0.0 };
    var vy = [2]f64{ 0.0, 29780.0 };
    var ax = [2]f64{ 0.0, 0.0 };
    var ay = [2]f64{ 0.0, 0.0 };
    const e0 = totalEnergy(rx, ry, vx, vy);
    var step: usize = 0;
    while (step < days) : (step += 1) {
        for (0..2) |i| { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
        computeAccel(rx, ry, &ax, &ay);
        for (0..2) |i| { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for (0..2) |i| { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        computeAccel(rx, ry, &ax, &ay);
        for (0..2) |i| { vx[i] += d2 * dt * ax[i]; vy[i] += d2 * dt * ay[i]; }
        for (0..2) |i| { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        computeAccel(rx, ry, &ax, &ay);
        for (0..2) |i| { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for (0..2) |i| { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
    }
    const e1 = totalEnergy(rx, ry, vx, vy);
    return @abs(e1 - e0) / @abs(e0);
}

pub fn main() !void {
    const t0 = std.time.nanoTimestamp();
    var a = [8]Cpx{
        .{ .re = 1, .im = 0 }, .{ .re = 2, .im = 0 }, .{ .re = 3, .im = 0 }, .{ .re = 0, .im = 0 },
        .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 },
    };
    var b = [8]Cpx{
        .{ .re = 4, .im = 0 }, .{ .re = 5, .im = 0 }, .{ .re = 6, .im = 0 }, .{ .re = 0, .im = 0 },
        .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 }, .{ .re = 0, .im = 0 },
    };
    fftRadix2(&a, false);
    fftRadix2(&b, false);
    for (0..8) |i| {
        const re = a[i].re * b[i].re - a[i].im * b[i].im;
        const im = a[i].re * b[i].im + a[i].im * b[i].re;
        a[i] = .{ .re = re, .im = im };
    }
    fftRadix2(&a, true);
    const drift = symplecticOrbit(30);
    var digest: [32]u8 = undefined;
    Sha256.hash("APEX_TOWER_OF_BABEL_E0", &digest, .{});
    const hex_digest = std.fmt.bytesToHex(digest, .lower);
    const elapsed_us = @as(f64, @floatFromInt(std.time.nanoTimestamp() - t0)) / 1000.0;
    const stdout = std.io.getStdOut().writer();
    try stdout.print(
        "{{\"engine\":\"native_zig\",\"orbit_days\":30,\"fft_convolution\":[{d},{d},{d},{d},{d}],\"symplectic_orbit_energy_drift\":{e:.15},\"symplectic_conserved\":{},\"sha256_selftest\":\"{s}\",\"elapsed_us\":{d:.2}}}\n",
        .{
            @as(i64, @intFromFloat(@round(a[0].re))),
            @as(i64, @intFromFloat(@round(a[1].re))),
            @as(i64, @intFromFloat(@round(a[2].re))),
            @as(i64, @intFromFloat(@round(a[3].re))),
            @as(i64, @intFromFloat(@round(a[4].re))),
            drift,
            drift < 1e-6,
            hex_digest,
            elapsed_us,
        },
    );
}
