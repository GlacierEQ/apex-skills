const math = @import("std").math;

const G_CONST: f64 = 6.67430e-11;
const M_SUN: f64 = 1.989e30;
const M_EARTH: f64 = 5.972e24;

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

export fn symplectic_orbit_drift(days: i32) f64 {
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
    var step: i32 = 0;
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

export fn bounded_add(a: i32, b: i32) i32 {
    return a +% b;
}
