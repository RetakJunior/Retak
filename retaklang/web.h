/* One request per process. The WSGI adapter sends validated NUL-delimited
 * key/value pairs via stdin. Returned slices live for the entire request. */
static char rk_request[65536];
static size_t rk_request_size;
static bool rk_request_loaded, rk_started;

static bool rk_web_is_static(rk_site site) {
    return !getenv("RETAK_METHOD");
}

static rk_str rk_web_env(const char *key, const char *fallback, rk_site site) {
    const char *s = getenv(key);
    if (!s) s = fallback;
    if (!rk_utf8((const unsigned char *)s, strlen(s))) rk_fail(site, "geçersiz istek metni");
    return (rk_str){s, NULL};
}

static rk_str rk_web_method(rk_site site) { return rk_web_env("RETAK_METHOD", "GET", site); }
static rk_str rk_web_path(rk_site site) { return rk_web_env("RETAK_PATH", "/", site); }

static rk_str rk_web_field(char kind, rk_str key, rk_site site) {
    if (!rk_request_loaded && !rk_web_is_static(site)) {
        rk_request_loaded = true;
        rk_request_size = fread(rk_request, 1, sizeof rk_request, stdin);
        if (ferror(stdin) || rk_request_size == sizeof rk_request)
            rk_fail(site, "geçersiz istek boyutu");
    }
    /* An unused byte at the end is always zero, including on truncated input. */
    size_t i = 0;
    while (i < rk_request_size) {
        const char *name = rk_request + i;
        i += strlen(name) + 1;
        if (i >= rk_request_size) rk_fail(site, "eksik istek alanı");
        const char *value = rk_request + i;
        size_t n = strlen(value);
        i += n + 1;
        if (i > rk_request_size || !rk_utf8((const unsigned char *)value, n))
            rk_fail(site, "geçersiz istek alanı");
        if (*name == kind && strcmp(name + 1, key.data) == 0)
            return (rk_str){value, NULL};
    }
    return (rk_str){"", NULL};
}

static rk_str rk_web_query(rk_str key, rk_site site) { return rk_web_field('Q', key, site); }
static rk_str rk_web_form(rk_str key, rk_site site) { return rk_web_field('F', key, site); }

static void rk_web_status(int64_t status, rk_site site) {
    if (rk_started) rk_fail(site, "durum kodu yanıttan önce verilmelidir");
    if (status != 200 && status != 201 && status != 303 && status != 400 &&
        status != 403 && status != 404 && status != 405 && status != 422)
        rk_fail(site, "desteklenmeyen HTTP durum kodu");
    rk_started = true;
    if (!rk_web_is_static(site)) printf("%d\n", (int)status);
}

/* The adapter buffers a response before sending any headers. */
static size_t rk_web_left = 8 * 1024 * 1024;
static void rk_web_write(const char *s, size_t n, rk_site site) {
    if (n > rk_web_left) rk_fail(site, "web yanıtı 8 MiB sınırını aşıyor");
    rk_web_left -= n;
    if (n && fwrite(s, 1, n, stdout) != n) rk_fail(site, "web yanıtı yazılamadı");
}

static void rk_web_html(rk_str literal, rk_site site) {
    if (!rk_started) rk_web_status(200, site);
    rk_web_write(literal.data, strlen(literal.data), site);
}

static void rk_web_text(rk_str value, rk_site site) {
    if (!rk_started) rk_web_status(200, site);
    const char *start = value.data;
    for (const char *p = start; *p; ++p) {
        const char *entity;
        switch (*p) {
            case '&': entity = "&amp;"; break;
            case '<': entity = "&lt;"; break;
            case '>': entity = "&gt;"; break;
            case '"': entity = "&quot;"; break;
            case 39: entity = "&#39;"; break;
            default: continue;
        }
        rk_web_write(start, (size_t)(p - start), site);
        rk_web_write(entity, strlen(entity), site);
        start = p + 1;
    }
    rk_web_write(start, strlen(start), site);
}
