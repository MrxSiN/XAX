/* #337 baseline arm (C is required here: the issue compares XAX with gcc -O2). The same input generator, contract
   and both algorithms as xax.algorithms.topk_u64; prints the sum of the k results as 8 little-endian bytes.
   Usage: topk <insertion|heap> <random|ascending> <n> <k> */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static uint64_t insertion(const uint64_t *in, uint64_t n, uint64_t *out, uint64_t k) {
    uint64_t m = 0;
    for (uint64_t i = 0; i < n; i++) {
        uint64_t v = in[i], j;
        if (m < k) j = m++;
        else if (v > out[k - 1]) j = k - 1;
        else continue;
        while (j > 0 && out[j - 1] < v) { out[j] = out[j - 1]; j--; }
        out[j] = v;
    }
    return m;
}

static void sift_down(uint64_t *out, uint64_t j, uint64_t v, uint64_t size) {
    for (;;) {
        uint64_t c = 2 * j + 1;
        if (c >= size) break;
        if (c + 1 < size && out[c + 1] < out[c]) c++;
        if (out[c] < v) { out[j] = out[c]; j = c; } else break;
    }
    out[j] = v;
}

static uint64_t heap(const uint64_t *in, uint64_t n, uint64_t *out, uint64_t k) {
    uint64_t m = 0;
    for (uint64_t i = 0; i < n; i++) {
        uint64_t v = in[i];
        if (m < k) {
            uint64_t j = m++;
            while (j > 0 && out[(j - 1) / 2] > v) { out[j] = out[(j - 1) / 2]; j = (j - 1) / 2; }
            out[j] = v;
        } else if (v > out[0]) sift_down(out, 0, v, m);
    }
    for (uint64_t e = m; e > 1;) { e--; uint64_t v = out[e]; out[e] = out[0]; sift_down(out, 0, v, e); }
    return m;
}

int main(int argc, char **argv) {
    if (argc != 5) return 2;
    uint64_t n = strtoull(argv[3], 0, 10), k = strtoull(argv[4], 0, 10), x = 337, sum = 0;
    uint64_t *in = malloc(8 * n + 8), *out = malloc(8 * k);
    int random = !strcmp(argv[2], "random");
    for (uint64_t i = 0; i < n; i++) { x = x * 6364136223846793005u + 1442695040888963407u; in[i] = random ? x : i; }
    uint64_t m = (!strcmp(argv[1], "heap") ? heap : insertion)(in, n, out, k);
    for (uint64_t j = 0; j < m; j++) sum += out[j];
    return write(1, &sum, 8) == 8 ? 0 : 1;
}
