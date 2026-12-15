// Guest init for M13.2b. Serial is the evidence channel. Only tty1 sees the stimuli.
#define _DEFAULT_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kd.h>
#include <linux/vt.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/utsname.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

static void require(int ok, const char *operation) {
    if (!ok) {
        dprintf(1, "\nE23_ERROR %s errno=%d\n", operation, errno);
        reboot(RB_POWER_OFF);
        _exit(1);
    }
}

static long long now_ns(void) {
    struct timespec t;
    require(clock_gettime(CLOCK_MONOTONIC, &t) == 0, "clock");
    return 1000000000LL*t.tv_sec + t.tv_nsec;
}

static void hex(const unsigned char *bytes, size_t n) {
    for (size_t i = 0; i < n; ++i) printf("%02x", bytes[i]);
}

static void screen(int memory) {
    unsigned char snapshot[8];
    require(pread(memory, snapshot, sizeof(snapshot), 0) == sizeof(snapshot), "vcsa1");
    hex(snapshot, sizeof(snapshot));
}

static void probe(int tty, const char *request) {
    unsigned char answer[256];
    size_t n = 0;
    long long start = now_ns(), remaining;
    const size_t size = strlen(request);
    require(write(tty, request, size) == (ssize_t)size, "query");
    // [LAW:verifiable-goals] Preserve the entire observation window, including late fragments.
    while ((remaining = start + 250000000 - now_ns()) > 0) {
        struct pollfd pfd = { .fd = tty, .events = POLLIN };
        int rc = poll(&pfd, 1, (int)((remaining + 999999)/1000000));
        require(rc >= 0, "poll");
        if (rc == 0) continue;
        require(pfd.revents == POLLIN, "tty readiness");
        ssize_t count = read(tty, answer + n, sizeof(answer) - n);
        require(count > 0 && n + count < sizeof(answer), "response");
        n += count;
    }
    long long elapsed = now_ns() - start;
    printf("{\"stimulus_hex\":\"");
    hex((const unsigned char *)request, size);
    printf("\",\"response_hex\":\"");
    hex(answer, n);
    printf("\",\"elapsed_ns\":%lld}", elapsed);
}

int main(void) {
    // [LAW:effects-at-boundaries] An ordinary invocation must never address the host's console.
    if (getpid() != 1) return 2;
    require(mount("devtmpfs", "/dev", "devtmpfs", 0, NULL) == 0, "devtmpfs");
    struct utsname os;
    require(uname(&os) == 0, "uname");
    int tty = open("/dev/tty1", O_RDWR | O_NOCTTY);
    require(tty >= 0, "tty1");
    struct vt_stat state;
    int mode;
    require(ioctl(tty, VT_GETSTATE, &state) == 0 && state.v_active == 1, "active VT");
    require(ioctl(tty, KDGETMODE, &mode) == 0 && mode == KD_TEXT, "text mode");
    int memory = open("/dev/vcsa1", O_RDONLY);
    require(memory >= 0, "vcsa1");
    struct winsize size;
    require(ioctl(tty, TIOCGWINSZ, &size) == 0, "grid");
    struct termios original = {0}, restored = {0};
    require(tcgetattr(tty, &original) == 0, "termios");
    struct termios raw = original;
    cfmakeraw(&raw);
    require(tcsetattr(tty, TCSAFLUSH, &raw) == 0, "raw");
    const char pattern[] = "\033[2J\033[H\033[31mX\033[0mY\033[3;7H";
    require(write(tty, pattern, sizeof(pattern)-1) == sizeof(pattern)-1, "markers");
    printf("\nE23VT {\"kernel\":\"%s\",\"active\":%d,\"kd_mode\":%d,\"grid\":[%d,%d],\"pattern_hex\":\"",
           os.release, state.v_active, mode, size.ws_row, size.ws_col);
    hex((const unsigned char *)pattern, sizeof(pattern)-1);
    printf("\",\"before_hex\":\"");
    screen(memory);
    printf("\",\"queries\":[");
    const char *queries[] = {"\033[6n", "\033[c", "\033[>q", "\033]10;?\033\\", "\033]11;?\033\\", "\033]999;C8-control\033\\"};
    for (size_t i = 0; i < sizeof(queries)/sizeof(queries[0]); ++i) {
        if (i) printf(",");
        probe(tty, queries[i]);
    }
    printf("],\"after_hex\":\"");
    screen(memory);
    require(tcsetattr(tty, TCSANOW, &original) == 0 && tcgetattr(tty, &restored) == 0, "restore");
    printf("\",\"termios_before\":\"");
    hex((const unsigned char *)&original, sizeof(original));
    printf("\",\"termios_after\":\"");
    hex((const unsigned char *)&restored, sizeof(restored));
    printf("\"}\n");
    fflush(stdout);
    close(memory);
    close(tty);
    reboot(RB_POWER_OFF);
    return 1;
}
