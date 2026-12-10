#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static const double G_CONST = 6.67430e-11;
static const double M_SUN = 1.989e30;
static const double M_EARTH = 5.972e24;

typedef struct {
    double re;
    double im;
} cpx_t;

static double now_us(void) {
    struct timespec ts;
    timespec_get(&ts, TIME_UTC);
    return (double)ts.tv_sec * 1e6 + (double)ts.tv_nsec / 1e3;
}

static void fft_radix2(cpx_t *a, size_t n, int invert) {
    for (size_t i = 1, j = 0; i < n; i++) {
        size_t bit = n >> 1;
        for (; j & bit; bit >>= 1) {
            j ^= bit;
        }
        j ^= bit;
        if (i < j) {
            cpx_t tmp = a[i];
            a[i] = a[j];
            a[j] = tmp;
        }
    }
    for (size_t len = 2; len <= n; len <<= 1) {
        double ang = 2.0 * M_PI / (double)len * (invert ? -1.0 : 1.0);
        cpx_t wlen = {cos(ang), sin(ang)};
        for (size_t i = 0; i < n; i += len) {
            cpx_t w = {1.0, 0.0};
            for (size_t j = 0; j < len / 2; j++) {
                cpx_t u = a[i + j];
                cpx_t v = {
                    a[i + j + len / 2].re * w.re - a[i + j + len / 2].im * w.im,
                    a[i + j + len / 2].re * w.im + a[i + j + len / 2].im * w.re
                };
                a[i + j].re = u.re + v.re;
                a[i + j].im = u.im + v.im;
                a[i + j + len / 2].re = u.re - v.re;
                a[i + j + len / 2].im = u.im - v.im;
                double next_re = w.re * wlen.re - w.im * wlen.im;
                double next_im = w.re * wlen.im + w.im * wlen.re;
                w.re = next_re;
                w.im = next_im;
            }
        }
    }
    if (invert) {
        for (size_t i = 0; i < n; i++) {
            a[i].re /= (double)n;
            a[i].im /= (double)n;
        }
    }
}

static double total_energy(const double rx[2], const double ry[2], const double vx[2], const double vy[2]) {
    double ke = 0.5 * M_SUN * (vx[0] * vx[0] + vy[0] * vy[0]) +
                0.5 * M_EARTH * (vx[1] * vx[1] + vy[1] * vy[1]);
    double dx = rx[1] - rx[0];
    double dy = ry[1] - ry[0];
    double r = sqrt(dx * dx + dy * dy);
    double pe = -G_CONST * M_SUN * M_EARTH / r;
    return ke + pe;
}

static void accel(const double rx[2], const double ry[2], double ax[2], double ay[2]) {
    double dx = rx[1] - rx[0];
    double dy = ry[1] - ry[0];
    double r2 = dx * dx + dy * dy;
    double inv_r3 = 1.0 / (r2 * sqrt(r2));
    double f = G_CONST * inv_r3;
    ax[0] = f * M_EARTH * dx;
    ay[0] = f * M_EARTH * dy;
    ax[1] = -f * M_SUN * dx;
    ay[1] = -f * M_SUN * dy;
}

static double run_symplectic_orbit(int days) {
    const double theta = 1.0 / (2.0 - cbrt(2.0));
    const double c1 = theta / 2.0;
    const double c2 = (1.0 - theta) / 2.0;
    const double d1 = theta;
    const double d2 = 1.0 - 2.0 * theta;
    const double dt = 86400.0;

    double rx[2] = {0.0, 1.496e11};
    double ry[2] = {0.0, 0.0};
    double vx[2] = {0.0, 0.0};
    double vy[2] = {0.0, 29780.0};
    double ax[2], ay[2];

    double e0 = total_energy(rx, ry, vx, vy);
    for (int step = 0; step < days; step++) {
        for (int i = 0; i < 2; i++) { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
        accel(rx, ry, ax, ay);
        for (int i = 0; i < 2; i++) { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for (int i = 0; i < 2; i++) { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        accel(rx, ry, ax, ay);
        for (int i = 0; i < 2; i++) { vx[i] += d2 * dt * ax[i]; vy[i] += d2 * dt * ay[i]; }
        for (int i = 0; i < 2; i++) { rx[i] += c2 * dt * vx[i]; ry[i] += c2 * dt * vy[i]; }
        accel(rx, ry, ax, ay);
        for (int i = 0; i < 2; i++) { vx[i] += d1 * dt * ax[i]; vy[i] += d1 * dt * ay[i]; }
        for (int i = 0; i < 2; i++) { rx[i] += c1 * dt * vx[i]; ry[i] += c1 * dt * vy[i]; }
    }
    double e1 = total_energy(rx, ry, vx, vy);
    return fabs(e1 - e0) / fabs(e0);
}

static double run_wave_fdtd(int steps) {
    const int n = 101;
    const double dx = 10.0 / (n - 1);
    const double dt = 0.05;
    const double c = 1.0;
    const double r2 = (c * dt / dx) * (c * dt / dx);
    double u_prev[101], u_curr[101], u_next[101];
    for (int i = 0; i < n; i++) {
        double x = i * dx;
        double d = (x - 5.0) / 0.8;
        u_curr[i] = exp(-0.5 * d * d);
        u_prev[i] = u_curr[i];
        u_next[i] = 0.0;
    }
    u_curr[0] = u_curr[n - 1] = 0.0;
    u_prev[0] = u_prev[n - 1] = 0.0;
    for (int s = 0; s < steps; s++) {
        u_next[0] = 0.0;
        u_next[n - 1] = 0.0;
        for (int i = 1; i < n - 1; i++) {
            u_next[i] = 2.0 * u_curr[i] - u_prev[i] + r2 * (u_curr[i + 1] - 2.0 * u_curr[i] + u_curr[i - 1]);
        }
        memcpy(u_prev, u_curr, sizeof(u_curr));
        memcpy(u_curr, u_next, sizeof(u_next));
    }
    double energy = 0.0;
    for (int i = 1; i < n - 1; i++) {
        double ut = (u_curr[i] - u_prev[i]) / dt;
        double ux = (u_curr[i + 1] - u_curr[i - 1]) / (2.0 * dx);
        energy += 0.5 * (ut * ut + c * c * ux * ux) * dx;
    }
    return energy;
}

int main(int argc, char **argv) {
    int days = 30;
    if (argc >= 2) {
        int parsed = atoi(argv[1]);
        if (parsed > 0) {
            days = parsed;
        }
    }
    double t0 = now_us();
    cpx_t a[8] = {{1, 0}, {2, 0}, {3, 0}, {0, 0}, {0, 0}, {0, 0}, {0, 0}, {0, 0}};
    cpx_t b[8] = {{4, 0}, {5, 0}, {6, 0}, {0, 0}, {0, 0}, {0, 0}, {0, 0}, {0, 0}};
    fft_radix2(a, 8, 0);
    fft_radix2(b, 8, 0);
    for (int i = 0; i < 8; i++) {
        double re = a[i].re * b[i].re - a[i].im * b[i].im;
        double im = a[i].re * b[i].im + a[i].im * b[i].re;
        a[i].re = re;
        a[i].im = im;
    }
    fft_radix2(a, 8, 1);
    double drift = run_symplectic_orbit(days);
    double wave_e = run_wave_fdtd(100);
    double elapsed = now_us() - t0;

    printf(
        "{\"engine\":\"native_c17\",\"orbit_days\":%d,\"fft_convolution\":[%ld,%ld,%ld,%ld,%ld],"
        "\"symplectic_orbit_energy_drift\":%.15e,\"symplectic_conserved\":%s,"
        "\"wave_fdtd_final_energy\":%.6f,\"elapsed_us\":%.2f}\n",
        days,
        lround(a[0].re), lround(a[1].re), lround(a[2].re), lround(a[3].re), lround(a[4].re),
        drift,
        drift < 1e-6 ? "true" : "false",
        wave_e,
        elapsed
    );
    return drift < 1e-6 ? 0 : 1;
}
