/* Public SQLite 3 ABI subset for Linux. No raw handle crosses into Retak. */
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
extern int sqlite3_open_v2(const char *, sqlite3 **, int, const char *);
extern int sqlite3_close(sqlite3 *);
extern int sqlite3_busy_timeout(sqlite3 *, int);
extern int sqlite3_prepare_v2(sqlite3 *, const char *, int, sqlite3_stmt **, const char **);
extern int sqlite3_bind_parameter_count(sqlite3_stmt *);
extern int sqlite3_bind_text(sqlite3_stmt *, int, const char *, int, void (*)(void *));
extern int sqlite3_step(sqlite3_stmt *);
extern int sqlite3_column_count(sqlite3_stmt *);
extern const unsigned char *sqlite3_column_text(sqlite3_stmt *, int);
extern int sqlite3_column_bytes(sqlite3_stmt *, int);
extern int sqlite3_column_type(sqlite3_stmt *, int);
extern int sqlite3_finalize(sqlite3_stmt *);

static sqlite3 *rk_db;
static sqlite3_stmt *rk_stmt;
static void rk_sql_close(void) {
    if (rk_stmt) sqlite3_finalize(rk_stmt);
    if (rk_db) sqlite3_close(rk_db);
}

static void rk_sql_prepare(rk_str sql, RK_STRINGS params, int columns, rk_site site) {
    if (!rk_db) {
        const char *path = getenv("RETAK_DATABASE");
        if (!path) path = "retak.sqlite3";
        if (!*path) rk_fail(site, "statik üretimde SQLite kullanılamaz");
        if (atexit(rk_sql_close)) rk_fail(site, "SQLite temizliği kaydedilemedi");
        /* READWRITE | CREATE | NOFOLLOW */
        if (sqlite3_open_v2(path, &rk_db, 2 | 4 | 0x01000000, NULL) ||
            sqlite3_busy_timeout(rk_db, 2000))
            rk_fail(site, "SQLite veritabanı açılamadı");
    }
    const char *tail = NULL;
    if (sqlite3_prepare_v2(rk_db, sql.data, -1, &rk_stmt, &tail) || !rk_stmt ||
        tail[strspn(tail, " \t\n\r")])
        rk_fail(site, "tek bir geçerli SQL komutu bekleniyor");
    if (sqlite3_column_count(rk_stmt) != columns)
        rk_fail(site, "execute sonuçsuz, query tek sütunlu komut gerektirir");
    if ((size_t)sqlite3_bind_parameter_count(rk_stmt) != params->len)
        rk_fail(site, "SQLite parametre sayısı uyuşmuyor");
    for (size_t i = 0; i < params->len; ++i) {
        if (sqlite3_bind_text(rk_stmt, (int)i + 1, params->items[i].data, -1,
                              (void (*)(void *))-1))
            rk_fail(site, "SQLite parametresi bağlanamadı");
    }
}

static void rk_sql_finish(int result, rk_site site) {
    int error = sqlite3_finalize(rk_stmt);
    rk_stmt = NULL;
    if (error || result != 101) rk_fail(site, "SQLite işlemi tamamlanamadı");
}

static void rk_sqlite_execute(rk_str sql, RK_STRINGS params, rk_site site) {
    rk_sql_prepare(sql, params, 0, site);
    rk_sql_finish(sqlite3_step(rk_stmt), site);
}

static RK_STRINGS rk_sqlite_query(rk_str sql, RK_STRINGS params, rk_site site) {
    rk_sql_prepare(sql, params, 1, site);
    RK_STRINGS rows = RK_STRINGS_new(site);
    int result;
    size_t remaining = 4 * 1024 * 1024;
    while ((result = sqlite3_step(rk_stmt)) == 100) {
        if (sqlite3_column_type(rk_stmt, 0) == 5) rk_fail(site, "NULL yerine COALESCE kullanın");
        const unsigned char *text = sqlite3_column_text(rk_stmt, 0);
        size_t n = (size_t)sqlite3_column_bytes(rk_stmt, 0);
        if (!text || n > remaining || rows->len >= 10000)
            rk_fail(site, "SQLite sorgu sonucu sınırı aşıldı");
        if (!rk_utf8(text, n)) rk_fail(site, "geçersiz SQLite metni");
        remaining -= n;
        size_t *refs = rk_resize(NULL, sizeof(size_t) + n + 1, site);
        *refs = 1;
        rk_str row = {memcpy(refs + 1, text, n + 1), refs};
        RK_STRINGS_append(rows, row, site);
        rk_str_drop(&row);
    }
    rk_sql_finish(result, site);
    return rows;
}
