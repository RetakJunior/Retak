"""Generate typed ownership helpers. Aggregate types form a finite DAG."""


def aggregate_helpers(symbol, keep, drop):
    return f"""
static inline {symbol} {symbol}_keep({symbol} v) {{
    {keep}
    return v;
}}
static inline void {symbol}_drop({symbol} *v) {{
    {drop}
}}"""


def list_helpers(symbol, element, managed):
    # Copy only initialized cells. Managed elements still need one retain each.
    clone = (
        f"for (size_t i = 0; i < v->len; ++i) {symbol}_append(out, v->items[i], site);"
        if managed
        else "if (v->len) memcpy(out->items, v->items, v->len * sizeof *v->items);\n    out->len = v->len;"
    )
    keep = f"{element}_keep(item)" if managed else "item"
    clear = f"while (v->len) {element}_drop(&v->items[--v->len]);" if managed else "v->len = 0;"
    return f"""
typedef struct {{
    size_t refs, len, cap;
    {element} *items;
}} *{symbol};

static inline {symbol} {symbol}_new(rk_site site) {{
    {symbol} v = rk_resize(NULL, sizeof *v, site);
    v->items = NULL;
    v->len = v->cap = 0;
    v->refs = 1;
    return v;
}}
static inline {symbol} {symbol}_keep({symbol} v) {{
    if (v) ++v->refs;
    return v;
}}
static inline void {symbol}_clear({symbol} v) {{
    {clear}
}}
static inline void {symbol}_drop({symbol} *slot) {{
    {symbol} v = *slot;
    if (v && --v->refs == 0) {{
        {symbol}_clear(v);
        rk_free(v->items);
        rk_free(v);
    }}
}}
static inline void {symbol}_reserve({symbol} v, uint64_t n, rk_site site) {{
    v->items = rk_reserve(v->items, &v->cap, n, sizeof *v->items, site);
}}
static inline void {symbol}_append({symbol} v, {element} item, rk_site site) {{
    if (v->len == v->cap)
        {symbol}_reserve(v, (uint64_t)v->len + 1, site);
    v->items[v->len++] = {keep};
}}
static inline {element} {symbol}_pop({symbol} v, rk_site site) {{
    if (!v->len) rk_fail(site, "boş listeden pop yapılamaz");
    return v->items[--v->len];
}}
static inline {symbol} {symbol}_copy({symbol} v, rk_site site) {{
    {symbol} out = {symbol}_new(site);
    {symbol}_reserve(out, v->len, site);
    {clone}
    return out;
}}"""
