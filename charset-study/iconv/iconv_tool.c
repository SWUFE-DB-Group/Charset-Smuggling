#include <errno.h>
#include <iconv.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *name;
    const char *iconv_name;
    const char *prefix;
} EncodingSpec;

static const EncodingSpec ENCODINGS[] = {
    {"gbk", "GBK", "GBK"},
    {"gb2312", "GB2312", "GB2312"},
    {"big5", "BIG5", "BIG5"},
    {"euc-kr", "EUC-KR", "EUC-KR"},
    {"euckr", "EUC-KR", "EUC-KR"},
    {"shift-jis", "SHIFT_JIS", "SHIFT-JIS"},
    {"shift_jis", "SHIFT_JIS", "SHIFT-JIS"},
    {"sjis", "SHIFT_JIS", "SHIFT-JIS"},
};

static void die_iconv(const char *msg)
{
    perror(msg);
    exit(1);
}

static void usage(const char *prog)
{
    fprintf(stderr,
            "Usage: %s [--encoding NAME] [--mode sets|chars] [--prefix PREFIX]\n"
            "Encodings: gbk, gb2312, big5, euc-kr, shift-jis\n"
            "Modes: sets, chars\n",
            prog);
}

static const EncodingSpec *lookup_encoding(const char *name)
{
    size_t i;

    for (i = 0; i < sizeof(ENCODINGS) / sizeof(ENCODINGS[0]); i++) {
        if (strcmp(name, ENCODINGS[i].name) == 0) {
            return &ENCODINGS[i];
        }
    }
    return NULL;
}

static void reset_iconv(iconv_t cd)
{
    if (iconv(cd, NULL, NULL, NULL, NULL) == (size_t)-1) {
        die_iconv("iconv reset");
    }
}

static bool iconv_convert(iconv_t cd, const unsigned char *inbytes,
                          size_t inlen, unsigned char *outbytes,
                          size_t outlen, size_t *out_used, int *err)
{
    char *inbuf = (char *)inbytes;
    char *outbuf = (char *)outbytes;
    size_t inbytesleft = inlen;
    size_t outbytesleft = outlen;
    size_t res;

    reset_iconv(cd);

    res = iconv(cd, &inbuf, &inbytesleft, &outbuf, &outbytesleft);
    if (res == (size_t)-1) {
        *err = errno;
        return false;
    }
    if (inbytesleft != 0) {
        *err = EINVAL;
        return false;
    }

    *out_used = outlen - outbytesleft;
    return true;
}

static bool is_valid_single(iconv_t cd, unsigned char b)
{
    unsigned char in[1] = {b};
    unsigned char out[16];
    size_t out_used = 0;
    int err = 0;

    if (!iconv_convert(cd, in, sizeof(in), out, sizeof(out), &out_used,
                       &err)) {
        if (err == EILSEQ || err == EINVAL) {
            return false;
        }
        errno = err;
        die_iconv("iconv single-byte probe");
    }

    return out_used == 4;
}

static bool is_valid_double(iconv_t cd_fwd, unsigned char lead,
                            unsigned char tail)
{
    unsigned char in[2] = {lead, tail};
    unsigned char utf32[8];
    size_t utf32_used = 0;
    int err = 0;

    if (!iconv_convert(cd_fwd, in, sizeof(in), utf32, sizeof(utf32),
                       &utf32_used, &err)) {
        if (err == EILSEQ || err == EINVAL) {
            return false;
        }
        errno = err;
        die_iconv("iconv double-byte forward");
    }

    if (utf32_used != 4) {
        return false;
    }

    return true;
}

static bool decode_bytes(iconv_t cd_to_utf32, iconv_t cd_utf8,
                         const unsigned char *bytes,
                         size_t len, unsigned int *codepoint, char *utf8_buf,
                         size_t utf8_buf_len, size_t *utf8_len)
{
    unsigned char utf32[8];
    size_t utf32_used = 0;
    int err = 0;

    if (!iconv_convert(cd_to_utf32, bytes, len, utf32, sizeof(utf32),
                       &utf32_used, &err)) {
        if (err == EILSEQ || err == EINVAL) {
            return false;
        }
        errno = err;
        die_iconv("iconv forward");
    }
    if (utf32_used != 4) {
        return false;
    }

    *codepoint = (unsigned int)utf32[0] | ((unsigned int)utf32[1] << 8) |
                 ((unsigned int)utf32[2] << 16) | ((unsigned int)utf32[3] << 24);

    if (!iconv_convert(cd_utf8, utf32, 4, (unsigned char *)utf8_buf,
                       utf8_buf_len, utf8_len, &err)) {
        if (err == EILSEQ || err == EINVAL) {
            return false;
        }
        errno = err;
        die_iconv("iconv utf8");
    }
    if (*utf8_len == 0 || *utf8_len >= utf8_buf_len) {
        return false;
    }
    utf8_buf[*utf8_len] = '\0';

    return true;
}

static void print_byte_set(FILE *out, const bool set[256])
{
    size_t i;

    for (i = 0; i < 256; i++) {
        if (!set[i]) {
            continue;
        }
        fprintf(out, "%02X\n", (unsigned int)i);
    }
}

static void print_pair_set(FILE *out, const bool valid_pair[256][256],
                           const bool valid_lead[256],
                           const bool valid_tail[256])
{
    size_t lead;
    size_t tail;

    for (lead = 0; lead < 256; lead++) {
        if (!valid_lead[lead]) {
            continue;
        }
        for (tail = 0; tail < 256; tail++) {
            if (!valid_tail[tail]) {
                continue;
            }
            if (valid_pair[lead][tail]) {
                continue;
            }
            fprintf(out, "%02X %02X\n", (unsigned int)lead,
                    (unsigned int)tail);
        }
    }
}

static int run_sets(const char *encoding, const char *prefix)
{
    const char *utf32 = "UTF-32LE";
    iconv_t cd_fwd = iconv_open(utf32, encoding);
    bool s0[256] = {false};
    bool valid_lead[256] = {false};
    bool valid_tail[256] = {false};
    bool valid_pair[256][256] = {{false}};
    size_t lead;

    if (cd_fwd == (iconv_t)-1) {
        die_iconv("iconv_open");
    }

    for (lead = 0; lead < 256; lead++) {
        if (is_valid_single(cd_fwd, (unsigned char)lead)) {
            s0[lead] = true;
        }
    }

    for (lead = 0; lead < 256; lead++) {
        size_t tail;

        for (tail = 0; tail < 256; tail++) {
            if (is_valid_double(cd_fwd, (unsigned char)lead,
                                (unsigned char)tail)) {
                valid_pair[lead][tail] = true;
                valid_lead[lead] = true;
                valid_tail[tail] = true;
            }
        }
    }

    {
        char path[256];
        FILE *f0;
        FILE *f_lead;
        FILE *f_tail;
        FILE *f_hole;

        snprintf(path, sizeof(path), "%s-S0.txt", prefix);
        f0 = fopen(path, "w");
        snprintf(path, sizeof(path), "%s-L2.txt", prefix);
        f_lead = fopen(path, "w");
        snprintf(path, sizeof(path), "%s-T2.txt", prefix);
        f_tail = fopen(path, "w");
        snprintf(path, sizeof(path), "%s-H2.txt", prefix);
        f_hole = fopen(path, "w");

        if (!f0 || !f_lead || !f_tail || !f_hole) {
            die_iconv("fopen output");
        }

        print_byte_set(f0, s0);
        print_byte_set(f_lead, valid_lead);
        print_byte_set(f_tail, valid_tail);
        print_pair_set(f_hole, valid_pair, valid_lead, valid_tail);

        fclose(f0);
        fclose(f_lead);
        fclose(f_tail);
        fclose(f_hole);
    }

    if (iconv_close(cd_fwd) == -1) {
        die_iconv("iconv_close");
    }

    return 0;
}

static int run_chars(const char *encoding, const char *prefix)
{
    const char *utf32 = "UTF-32LE";
    const char *utf8 = "UTF-8";
    iconv_t cd_to_utf32 = iconv_open(utf32, encoding);
    iconv_t cd_utf8 = iconv_open(utf8, utf32);
    FILE *out;
    unsigned char bytes[2];
    char bytes_hex[8];
    char utf8_buf[8];
    size_t utf8_len = 0;
    unsigned int codepoint = 0;
    size_t b1;
    char out_path[256];

    if (cd_to_utf32 == (iconv_t)-1 || cd_utf8 == (iconv_t)-1) {
        die_iconv("iconv_open");
    }

    snprintf(out_path, sizeof(out_path), "%s-CHARS.txt", prefix);
    out = fopen(out_path, "w");
    if (!out) {
        die_iconv("fopen");
    }

    for (b1 = 0; b1 < 256; b1++) {
        bytes[0] = (unsigned char)b1;
        if (!decode_bytes(cd_to_utf32, cd_utf8, bytes, 1,
                          &codepoint, utf8_buf, sizeof(utf8_buf), &utf8_len)) {
            continue;
        }
        snprintf(bytes_hex, sizeof(bytes_hex), "%02X", (unsigned int)b1);
        fprintf(out, "%s\tU+%04X\t%.*s\n", bytes_hex, codepoint,
                (int)utf8_len, utf8_buf);
    }

    for (b1 = 0; b1 < 256; b1++) {
        size_t b2;
        bytes[0] = (unsigned char)b1;
        for (b2 = 0; b2 < 256; b2++) {
            bytes[1] = (unsigned char)b2;
            if (!decode_bytes(cd_to_utf32, cd_utf8, bytes, 2,
                              &codepoint, utf8_buf, sizeof(utf8_buf),
                              &utf8_len)) {
                continue;
            }
            snprintf(bytes_hex, sizeof(bytes_hex), "%02X %02X",
                     (unsigned int)b1, (unsigned int)b2);
            fprintf(out, "%s\tU+%04X\t%.*s\n", bytes_hex, codepoint,
                    (int)utf8_len, utf8_buf);
        }
    }

    fclose(out);

    if (iconv_close(cd_to_utf32) == -1 || iconv_close(cd_utf8) == -1) {
        die_iconv("iconv_close");
    }

    return 0;
}

int main(int argc, char **argv)
{
    const char *encoding_arg = "gbk";
    const char *mode = "sets";
    const char *prefix = NULL;
    const EncodingSpec *spec = NULL;
    const char *encoding;
    size_t i;

    for (i = 1; i < (size_t)argc; i++) {
        if (strcmp(argv[i], "--encoding") == 0 && i + 1 < (size_t)argc) {
            encoding_arg = argv[++i];
        } else if (strcmp(argv[i], "--mode") == 0 && i + 1 < (size_t)argc) {
            mode = argv[++i];
        } else if (strcmp(argv[i], "--prefix") == 0 && i + 1 < (size_t)argc) {
            prefix = argv[++i];
        } else if (strcmp(argv[i], "-h") == 0 ||
                   strcmp(argv[i], "--help") == 0) {
            usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            usage(argv[0]);
            return 1;
        }
    }

    spec = lookup_encoding(encoding_arg);
    if (spec) {
        encoding = spec->iconv_name;
        if (!prefix) {
            prefix = spec->prefix;
        }
    } else {
        encoding = encoding_arg;
        if (!prefix) {
            prefix = encoding_arg;
        }
    }

    if (strcmp(mode, "sets") == 0) {
        return run_sets(encoding, prefix);
    }
    if (strcmp(mode, "chars") == 0) {
        return run_chars(encoding, prefix);
    }

    fprintf(stderr, "Unknown mode: %s\n", mode);
    usage(argv[0]);
    return 1;
}
