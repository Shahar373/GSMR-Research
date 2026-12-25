/* A stand-in for the SDRplay library in tests. It implements the documented calls that gsmr_rf uses, with the layouts of
 * the public API specification 3.15, and generates a tone and noise in its own thread. It contains nothing of the vendor's
 * library and never touches hardware. Tests control it through the mock_* functions. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#define EXPORT __declspec(dllexport)
typedef HANDLE thread_t;
#define THREAD DWORD WINAPI
static void start_thread(thread_t *t, LPTHREAD_START_ROUTINE f) { *t = CreateThread(NULL, 0, f, NULL, 0, NULL); }
static void join_thread(thread_t t) { WaitForSingleObject(t, INFINITE); CloseHandle(t); }
static double now(void) { LARGE_INTEGER f, c; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&c); return (double)c.QuadPart / f.QuadPart; }
static void nap(void) { Sleep(1); }
#else
#include <pthread.h>
#include <time.h>
#define EXPORT __attribute__((visibility("default")))
typedef pthread_t thread_t;
#define THREAD void *
static void start_thread(thread_t *t, void *(*f)(void *)) { pthread_create(t, NULL, f, NULL); }
static void join_thread(thread_t t) { pthread_join(t, NULL); }
static double now(void) { struct timespec s; clock_gettime(CLOCK_MONOTONIC, &s); return s.tv_sec + 1e-9 * s.tv_nsec; }
static void nap(void) { struct timespec s = {0, 1000000}; nanosleep(&s, NULL); }
#endif

typedef struct { char serial[64]; unsigned char hw; int tuner, duo; unsigned char valid; double fs; void *dev; } Device;
typedef struct { double hz; unsigned char sync, recal; } Fs;
typedef struct { unsigned char hdr, bias; int antenna; unsigned char rf, dab; } Dx;
typedef struct { double ppm; Fs fs; unsigned sync[2]; unsigned char reset[3]; int mode; unsigned packet; unsigned char rf_notch, dab_notch,
    ext; int duo_ext; Dx dx; } DevParams;
typedef struct { int gr; unsigned char lna, sync; int min; float current, max, low; } Gain;
typedef struct { double hz; unsigned char sync; } Rf;
typedef struct { unsigned char cal, speed; int track, refresh; } Dc;
typedef struct { int bw, iftype, lo; Gain gain; Rf rf; Dc dc; } Tuner;
typedef struct { int mode, setpoint; unsigned short t[4]; int sync; } Agc;
typedef struct { unsigned char dc, iq, dec_on, dec, wide; Agc agc; int adsb; } Control;
typedef struct { unsigned char bias; int am, antenna; unsigned char notch; } Rsp2;
typedef struct { unsigned char bias; int am; unsigned char n[5]; } Duo;
typedef struct { Tuner tuner; Control control; unsigned char bias; Rsp2 rsp2; Duo duo; int hdr_bw; } Channel;
typedef struct { DevParams *dev; Channel *a, *b; } Params;
typedef struct { char file[256], function[256]; int line; char message[1024]; } Info;
typedef struct { unsigned first; int gr, rf, fs; unsigned n; } Stream;
typedef union { struct { unsigned gr, lna; double gain; } gain; int overload; } Event;
typedef struct { void (*a)(short *, short *, Stream *, unsigned, unsigned, void *); void *b; void (*event)(int, int, Event *, void *); } Callbacks;

enum { OK = 0, FAIL = 1, INVALID = 2, RANGE = 3, ALREADY = 9, NOT_INIT = 10, NO_SERVICE = 14 };
enum { N_OPEN, N_CLOSE, N_LOCK, N_UNLOCK, N_LIST, N_SELECT, N_RELEASE, N_PARAMS, N_INIT, N_UNINIT, N_UPDATE, N_CALLS };

static struct {
    float version;
    int plugged, hw, valid, busy, fail[N_CALLS], fail_left[N_CALLS], calls[N_CALLS], opened, locked, selected;
    int skip_samples, muted, event, event_value, count_before_decimation, ignore_rf_flag;
    double tone_hz, tone_db, noise_db, speed;
} m = {.version = 3.15f, .plugged = 1, .hw = 6, .valid = 1, .tone_hz = 100.25e6, .tone_db = -20, .noise_db = -60, .speed = 1};

static DevParams dev;
static Channel channel;
static Params params = {&dev, &channel, NULL};
static Callbacks callbacks;
static void *context;
static thread_t thread;
static volatile int running;
static volatile double tuned, rate;
static volatile int rf_flag, gr_flag;
static volatile unsigned last_flags;
static Info info;

static int call(int which) {
    m.calls[which]++;
    if (m.fail[which] && (m.fail_left[which] < 0 || m.fail_left[which]-- > 0)) return m.fail[which];
    return which == N_OPEN || m.opened ? OK : NO_SERVICE;
}

static int table_lna(int state) {
    static const int upto420[] = {0, 6, 12, 18, 20, 26, 32, 38, 57, 62};
    return upto420[state > 9 ? 9 : state];
}

#define PACKET 1008
#define NOISE (1 << 16)
static float noise[2 * NOISE];

static THREAD stream(void *unused) {
    short i[PACKET], q[PACKET];
    double begin = now(), sent = 0, phase = 0;
    unsigned counter = 0, at = 0, reset = 1;
    (void)unused;
    while (running) {
        double due = (now() - begin) * rate * m.speed;
        if (due - sent > rate) sent = due - rate; /* a slow machine does not have to catch up more than one second */
        while (running && sent + PACKET <= due) {
            double gain = pow(10, (60 - channel.tuner.gain.gr - table_lna(channel.tuner.gain.lna)) / 20.0) * 32768;
            double a = gain * pow(10, m.tone_db / 20), s = gain * pow(10, m.noise_db / 20) / sqrt(2);
            double offset = m.tone_hz - tuned, step = 2 * M_PI * offset / rate;
            int inside = fabs(offset) < rate / 2, unit = m.count_before_decimation && channel.control.dec_on ? channel.control.dec : 1;
            Stream p = {counter, gr_flag, rf_flag && !m.ignore_rf_flag, 0, PACKET};
            for (int k = 0; k < PACKET; k++) {
                double x = s * noise[2 * at], y = s * noise[2 * at + 1];
                at = (at + 1 + (k == 0 ? (unsigned)rand() % 97 : 0)) % NOISE;
                if (inside) { x += a * cos(phase); y += a * sin(phase); phase += step; }
                i[k] = (short)(x > 32767 ? 32767 : x < -32768 ? -32768 : lrint(x));
                q[k] = (short)(y > 32767 ? 32767 : y < -32768 ? -32768 : lrint(y));
            }
            phase = fmod(phase, 2 * M_PI);
            rf_flag = gr_flag = 0;
            if (m.skip_samples) { counter += m.skip_samples * unit; p.first = counter; m.skip_samples = 0; }
            if (!m.muted && m.plugged) callbacks.a(i, q, &p, PACKET, reset, context);
            reset = 0;
            counter += PACKET * unit;
            sent += PACKET;
        }
        if (m.event) {
            Event e = {.gain = {45, 26, 33.5}};
            int which = m.event - 1;
            if (which == 1) e.overload = m.event_value;
            m.event = 0;
            callbacks.event(which, 1, &e, context);
        }
        nap();
    }
    return 0;
}

static void defaults(void) {
    memset(&dev, 0, sizeof dev);
    memset(&channel, 0, sizeof channel);
    dev.fs.hz = 2e6;
    channel.tuner.bw = 200; channel.tuner.lo = 1; channel.tuner.gain.gr = 50; channel.tuner.gain.min = 20; channel.tuner.rf.hz = 200e6;
    channel.control.dc = channel.control.iq = 1; channel.control.dec = 1; channel.control.agc.mode = 2; channel.control.agc.setpoint = -60;
    channel.bias = 1; /* wrong on purpose: the program has to switch it off */
}

static int check(void) {
    Tuner *t = &channel.tuner;
    int d = channel.control.dec, bw = t->bw;
    if (dev.fs.hz < 2e6 || dev.fs.hz > 10.66e6 || t->rf.hz < 1e3 || t->rf.hz > 2e9) return RANGE;
    if (t->gain.gr < 20 || t->gain.gr > 59 || t->gain.lna > 9 || channel.control.agc.mode < 0 || channel.control.agc.mode > 4) return RANGE;
    if (d != 1 && d != 2 && d != 4 && d != 8 && d != 16 && d != 32) return RANGE;
    if (bw != 200 && bw != 300 && bw != 600 && bw != 1536 && bw != 5000 && bw != 6000 && bw != 7000 && bw != 8000) return RANGE;
    t->gain.current = 100.0f - t->gain.gr - table_lna(t->gain.lna);
    return OK;
}

EXPORT int sdrplay_api_Open(void) { int e = call(N_OPEN); if (!e) m.opened = 1; return e; }
EXPORT int sdrplay_api_Close(void) { int e = call(N_CLOSE); m.opened = 0; return e; }
EXPORT int sdrplay_api_LockDeviceApi(void) { int e = call(N_LOCK); if (!e) m.locked++; return e; }
EXPORT int sdrplay_api_UnlockDeviceApi(void) { int e = call(N_UNLOCK); if (!e) m.locked--; return e; }
EXPORT int sdrplay_api_ApiVersion(float *v) { *v = m.version; return OK; }
EXPORT int sdrplay_api_GetDevices(Device *d, unsigned *n, unsigned max) {
    int e = call(N_LIST);
    *n = 0;
    if (e || !m.plugged || m.busy || m.selected || !max) return e;
    memset(d, 0, sizeof *d);
    strcpy(d->serial, "MOCK000001");
    d->hw = m.hw; d->tuner = 1; d->valid = m.valid;
    *n = 1;
    return OK;
}
EXPORT int sdrplay_api_SelectDevice(Device *d) {
    int e = call(N_SELECT);
    if (e) return e;
    if (!m.locked || strcmp(d->serial, "MOCK000001")) return INVALID;
    m.selected = 1; d->dev = &dev; defaults();
    return OK;
}
EXPORT int sdrplay_api_ReleaseDevice(Device *d) { int e = call(N_RELEASE); m.selected = 0; (void)d; return e; }
EXPORT int sdrplay_api_GetDeviceParams(void *h, Params **p) { int e = call(N_PARAMS); if (e) return e; if (h != &dev) return NOT_INIT; *p = &params; return OK; }
EXPORT int sdrplay_api_Init(void *h, Callbacks *c, void *cx) {
    int e = call(N_INIT);
    if (e) { strcpy(info.message, "mock message"); return e; }
    if (h != &dev || !m.selected) return NOT_INIT;
    if (running) return ALREADY;
    if ((e = check())) return e;
    for (int k = 0; k < 2 * NOISE; k++) {
        double u = (rand() + 1.0) / (RAND_MAX + 2.0), v = (rand() + 1.0) / (RAND_MAX + 2.0);
        noise[k] = (float)(sqrt(-2 * log(u)) * cos(2 * M_PI * v));
    }
    callbacks = *c; context = cx; tuned = channel.tuner.rf.hz;
    rate = dev.fs.hz / (channel.control.dec_on ? channel.control.dec : 1);
    running = 1;
    start_thread(&thread, stream);
    return OK;
}
EXPORT int sdrplay_api_Uninit(void *h) {
    int e = call(N_UNINIT);
    (void)h;
    if (running) { running = 0; join_thread(thread); }
    return e;
}
EXPORT int sdrplay_api_Update(void *h, int tuner, unsigned flags, unsigned more) {
    int e = call(N_UPDATE);
    (void)more;
    last_flags = flags;
    if (e) return e;
    if (h != &dev || tuner != 1) return INVALID;
    if (!running) return NOT_INIT;
    if ((e = check())) return e;
    if (flags & 0x20000) { tuned = channel.tuner.rf.hz; rf_flag = 1; }
    if (flags & 0x8000) gr_flag = 1;
    return OK;
}
EXPORT Info *sdrplay_api_GetLastError(Device *d) { (void)d; return &info; }

/* ---- control by the tests */
EXPORT void mock_reset(void) {
    memset(m.fail, 0, sizeof m.fail); memset(m.calls, 0, sizeof m.calls); memset(&info, 0, sizeof info);
    m.version = 3.15f; m.plugged = m.valid = 1; m.hw = 6; m.busy = m.skip_samples = m.muted = m.event = m.count_before_decimation = 0;
    m.ignore_rf_flag = 0; m.tone_hz = 100.25e6; m.tone_db = -20; m.noise_db = -60; m.speed = 1;
}
EXPORT void mock_version(float v) { m.version = v; }
EXPORT void mock_fail(int which, int error, int times) { m.fail[which] = error; m.fail_left[which] = times; } /* times < 0: always */
EXPORT int mock_calls(int which) { return m.calls[which]; }
EXPORT void mock_plug(int plugged) { m.plugged = plugged; }
EXPORT void mock_device(int hw, int valid, int busy) { m.hw = hw; m.valid = valid; m.busy = busy; }
EXPORT void mock_signal(double hz, double db, double noise_db) { m.tone_hz = hz; m.tone_db = db; m.noise_db = noise_db; }
EXPORT void mock_speed(double s) { m.speed = s; }
EXPORT void mock_skip(int samples) { m.skip_samples = samples; }
EXPORT void mock_mute(int on) { m.muted = on; }
EXPORT void mock_event(int event, int value) { m.event_value = value; m.event = event + 1; }
EXPORT void mock_counting(int before_decimation, int ignore_rf_flag) { m.count_before_decimation = before_decimation; m.ignore_rf_flag = ignore_rf_flag; }
EXPORT int mock_state(int what) {
    return what == 0 ? m.opened : what == 1 ? m.selected : what == 2 ? running : what == 3 ? m.locked : what == 4 ? channel.bias : what == 5 ? (int)last_flags
        : what == 6 ? channel.control.agc.mode : what == 7 ? channel.tuner.gain.gr : what == 8 ? channel.tuner.gain.lna : what == 9 ? channel.tuner.bw
        : what == 10 ? channel.control.dec : what == 11 ? dev.rf_notch : -1;
}
EXPORT double mock_tuned(void) { return tuned; }
EXPORT int mock_layout(int what) {
    static const size_t v[] = {sizeof(Device), offsetof(Device, dev), sizeof(DevParams), offsetof(DevParams, rf_notch), sizeof(Channel),
        offsetof(Channel, tuner.gain), offsetof(Channel, tuner.rf), offsetof(Channel, control.agc), offsetof(Channel, bias), offsetof(Channel, hdr_bw), sizeof(Info)};
    return what < (int)(sizeof v / sizeof *v) ? (int)v[what] : -1;
}
