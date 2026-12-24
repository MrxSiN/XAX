/* Browser twin of benchmarks/jsonmin.py for Emscripten (XAX_BENCHMARKS.md 15.0f): the parser of jsonmin.c; the
 * document is the body's text when the module starts, and the result replaces it. The two functions below are the
 * glue the XAX page generates for body_text_copy and set_body_text. For measurement only. */
#define main jsonmin_command_main
#include "jsonmin.c"
#undef main
#include <emscripten.h>

EM_JS(unsigned, body_text_copy, (unsigned char *buffer, unsigned capacity), {
    const bytes = new TextEncoder().encode(document.body.textContent);
    HEAPU8.set(bytes.subarray(0, capacity), buffer);
    return bytes.length;
});

EM_JS(void, set_body_text, (const unsigned char *buffer, unsigned length), {
    document.body.textContent = new TextDecoder().decode(HEAPU8.subarray(buffer, buffer + length));
});

int main(void) {
#ifdef JSONMIN_NULL /* the null arm (ADR-430 (1)): the same page and runtime with none of the workload */
    set_body_text((const unsigned char *)"0", 1);
    return 0;
#else
    in = malloc(CAPACITY + 1);
    out = malloc(CAPACITY + 1);
    if (!in || !out) return 2;
    len = body_text_copy(in, CAPACITY);
    if (len > CAPACITY) {
        set_body_text(out, 0);
        return 2;
    }
    int status = value(0);
    if (!status) { ws(); if (pos != len) status = 13; }
    if (status) {
        set_body_text(out, (unsigned)snprintf((char *)out, CAPACITY, "jsonmin: invalid JSON at byte %u\n", pos));
        return 1;
    }
    out[olen++] = '\n';
    set_body_text(out, olen);
    return 0;
#endif
}
