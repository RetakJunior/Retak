/* GTK owns the widget tree. Retak holds only bounded IDs, never GTK pointers.
 * Events are drained synchronously at frame boundaries on the main thread. */
#include <time.h>
#include <locale.h>
#define RK_CONNECT(w, event, fn, data) \
    g_signal_connect_data(w, event, (GCallback)(fn), data, NULL, 0)
#define RK_MAX_CONTROLS 128
#define RK_MAX_KEYS 256

typedef struct {
    GtkWidget *widget;
    bool input, activated;
} rk_control;

static struct {
    GtkWidget *window, *canvas;
    cairo_surface_t *surface;
    cairo_t *brush;
    int width, height, count;
    rk_control controls[RK_MAX_CONTROLS];
    unsigned held[RK_MAX_KEYS], pressed[RK_MAX_KEYS];
    int mouse_x, mouse_y;
    bool clicked, mouse_down, started, shown;
    int64_t last;
} rk_ui;

static int rk_on_draw(GtkWidget *widget, cairo_t *cr, void *data) {
    cairo_set_source_surface(cr, rk_ui.surface, 0, 0);
    cairo_paint(cr);
    return 0;  /* allow GTK to draw the children */
}

static void rk_on_destroy(GtkWidget *widget, void *data) {
    rk_ui.window = NULL;
}

static void rk_ui_release(void) {
    if (rk_ui.window) gtk_widget_destroy(rk_ui.window);
    if (rk_ui.brush) cairo_destroy(rk_ui.brush);
    if (rk_ui.surface) cairo_surface_destroy(rk_ui.surface);
    rk_ui.brush = NULL;
    rk_ui.surface = NULL;
}

static int rk_on_blur(GtkWidget *widget, GdkEvent *event, void *data) {
    memset(rk_ui.held, 0, sizeof rk_ui.held);
    rk_ui.mouse_down = false;
    return 0;
}

static unsigned *rk_key_slot(unsigned *keys, unsigned key) {
    unsigned *empty = NULL;
    for (int i = 0; i < RK_MAX_KEYS; i++) {
        if (keys[i] == key) return keys + i;
        if (!keys[i] && !empty) empty = keys + i;
    }
    return empty;
}

static int rk_on_key(GtkWidget *widget, GdkEvent *event, void *press) {
    unsigned key;
    if (!gdk_event_get_keyval(event, &key) || !key) return 0;
    key = gdk_keyval_to_lower(key);
    unsigned *slot = rk_key_slot(rk_ui.held, key);
    if (slot && press && !*slot) {
        *slot = key;
        unsigned *edge = rk_key_slot(rk_ui.pressed, key);
        if (edge) *edge = key;
    } else if (slot && !press) *slot = 0;
    return 0;
}

static int rk_on_mouse(GtkWidget *widget, GdkEvent *event, void *press) {
    double x, y;
    if (gdk_event_get_coords(event, &x, &y) &&
        x >= -1000000 && x <= 1000000 && y >= -1000000 && y <= 1000000) {
        rk_ui.mouse_x = (int)x;
        rk_ui.mouse_y = (int)y;
    }
    unsigned button;
    if (gdk_event_get_button(event, &button) && button == 1) {
        rk_ui.mouse_down = press != NULL;
        if (press) rk_ui.clicked = true;
    }
    return 0;
}

static void rk_on_activate(GtkWidget *widget, void *data) {
    ((rk_control *)data)->activated = true;
}

static int rk_range(int64_t value, int lo, int hi, rk_site site, const char *reason) {
    if (value < lo || value > hi) rk_fail(site, reason);
    return (int)value;
}

static void rk_ui_require(rk_site site) {
    if (!rk_ui.window) rk_fail(site, "önce desktop.window ile pencere açın");
}

static void rk_ui_window(rk_str title, int64_t w, int64_t h, rk_site site) {
    if (rk_ui.started) rk_fail(site, "yalnızca bir pencere açılabilir");
    rk_ui.width = rk_range(w, 1, 4096, site, "pencere genişliği 1..4096 olmalı");
    rk_ui.height = rk_range(h, 1, 4096, site, "pencere yüksekliği 1..4096 olmalı");
    if (!gtk_init_check(NULL, NULL)) rk_fail(site, "GTK 3 ekranı açılamadı (DISPLAY veya Wayland)");
    setlocale(LC_NUMERIC, "C");  /* GTK must not change Retak number formatting. */
    if (atexit(rk_ui_release)) rk_fail(site, "pencere temizliği kaydedilemedi");
    rk_ui.started = true;
    rk_ui.surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, rk_ui.width, rk_ui.height);
    rk_ui.brush = cairo_create(rk_ui.surface);
    if (cairo_status(rk_ui.brush)) rk_fail(site, "çizim alanı oluşturulamadı");
    GtkWidget *window = rk_ui.window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title((GtkWindow *)window, title.data);
    gtk_window_set_resizable((GtkWindow *)window, 0);
    rk_ui.canvas = gtk_fixed_new();
    gtk_widget_set_size_request(rk_ui.canvas, rk_ui.width, rk_ui.height);
    gtk_container_add((GtkContainer *)window, rk_ui.canvas);
    gtk_widget_add_events(window, GDK_POINTER_MOTION_MASK | GDK_BUTTON_PRESS_MASK |
                                  GDK_BUTTON_RELEASE_MASK);
    RK_CONNECT(window, "destroy", rk_on_destroy, NULL);
    RK_CONNECT(window, "key-press-event", rk_on_key, window);
    RK_CONNECT(window, "key-release-event", rk_on_key, NULL);
    RK_CONNECT(window, "focus-out-event", rk_on_blur, NULL);
    RK_CONNECT(window, "button-press-event", rk_on_mouse, window);
    RK_CONNECT(window, "button-release-event", rk_on_mouse, NULL);
    RK_CONNECT(window, "motion-notify-event", rk_on_mouse, NULL);
    RK_CONNECT(rk_ui.canvas, "draw", rk_on_draw, NULL);
}

static void rk_ui_close(rk_site site) {
    rk_ui_release();
}

static int64_t rk_clock_ns(rk_site site) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) rk_fail(site, "saat okunamadı");
    return (int64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}

static int64_t rk_ui_time_ms(rk_site site) {
    return rk_clock_ns(site) / 1000000;
}

static bool rk_ui_frame(int64_t fps, rk_site site) {
    if (!rk_ui.started) rk_ui_require(site);
    if (!rk_ui.window) return false;
    rk_range(fps, 1, 240, site, "kare hızı 1..240 olmalı");
    memset(rk_ui.pressed, 0, sizeof rk_ui.pressed);
    rk_ui.clicked = false;
    for (int i = 0; i < rk_ui.count; i++) rk_ui.controls[i].activated = false;
    if (!rk_ui.shown) {
        gtk_widget_show_all(rk_ui.window);
        rk_ui.shown = true;
    }
    if (cairo_status(rk_ui.brush)) rk_fail(site, "çizim başarısız");
    gtk_widget_queue_draw(rk_ui.canvas);
    int64_t deadline = rk_ui.last + 1000000000 / fps;
    for (;;) {
        for (int i = 0; i < 256 && gtk_events_pending(); i++) {
            gtk_main_iteration_do(0);
            if (!rk_ui.window) { rk_ui_release(); return false; }
        }
        int64_t now = rk_clock_ns(site);
        if (now >= deadline) { rk_ui.last = now; return true; }
        int64_t ns = deadline - now;
        /* Keep handling input and close requests even at low target rates. */
        struct timespec pause = {0, ns < 8000000 ? ns : 8000000};
        nanosleep(&pause, NULL);
    }
}

static bool rk_key_query(unsigned *keys, rk_str name, rk_site site) {
    rk_ui_require(site);
    unsigned key = gdk_keyval_from_name(name.data);
    if (!key || key == 0xffffff) rk_fail(site, "bilinmeyen tuş adı");
    key = gdk_keyval_to_lower(key);
    unsigned *slot = rk_key_slot(keys, key);
    return slot && *slot == key;
}

static bool rk_ui_pressed(rk_str name, rk_site site) {
    return rk_key_query(rk_ui.pressed, name, site);
}
static bool rk_ui_down(rk_str name, rk_site site) {
    return rk_key_query(rk_ui.held, name, site);
}
static int64_t rk_ui_mouse_x(rk_site site) { rk_ui_require(site); return rk_ui.mouse_x; }
static int64_t rk_ui_mouse_y(rk_site site) { rk_ui_require(site); return rk_ui.mouse_y; }
static bool rk_ui_mouse_down(rk_site site) { rk_ui_require(site); return rk_ui.mouse_down; }
static bool rk_ui_clicked(rk_site site) { rk_ui_require(site); return rk_ui.clicked; }

static cairo_t *rk_paint(int64_t color, rk_site site) {
    rk_ui_require(site);
    int c = rk_range(color, 0, 0xffffff, site, "renk 0x000000..0xFFFFFF olmalı");
    cairo_set_source_rgb(rk_ui.brush, (c >> 16) / 255.0, ((c >> 8) & 255) / 255.0,
                        (c & 255) / 255.0);
    return rk_ui.brush;
}

static int rk_coord(int64_t n, rk_site site) {
    return rk_range(n, -1000000, 1000000, site, "çizim koordinatı sınır dışında");
}

static void rk_ui_clear(int64_t color, rk_site site) {
    cairo_paint(rk_paint(color, site));
}

#define RK_PI 3.141592653589793
static void rk_ui_rect(int64_t x, int64_t y, int64_t w, int64_t h, int64_t radius,
                       int64_t color, rk_site site) {
    cairo_t *c = rk_paint(color, site);
    rk_coord(x, site); rk_coord(y, site);
    rk_range(w, 1, 1000000, site, "geçersiz genişlik");
    rk_range(h, 1, 1000000, site, "geçersiz yükseklik");
    int r = rk_range(radius, 0, (w < h ? w : h) / 2, site, "geçersiz köşe yarıçapı");
    if (r) {
        cairo_arc(c, x+w-r, y+r, r, -RK_PI/2, 0);
        cairo_arc(c, x+w-r, y+h-r, r, 0, RK_PI/2);
        cairo_arc(c, x+r, y+h-r, r, RK_PI/2, RK_PI);
        cairo_arc(c, x+r, y+r, r, RK_PI, 1.5*RK_PI);
    } else cairo_rectangle(c, x, y, w, h);
    cairo_fill(c);
}

static void rk_ui_circle(int64_t x, int64_t y, int64_t r, int64_t color, rk_site site) {
    cairo_t *c = rk_paint(color, site);
    rk_range(r, 1, 1000000, site, "geçersiz yarıçap");
    cairo_arc(c, rk_coord(x, site), rk_coord(y, site), r, 0, 2*RK_PI);
    cairo_fill(c);
}

static void rk_ui_line(int64_t x, int64_t y, int64_t x2, int64_t y2, int64_t width,
                       int64_t color, rk_site site) {
    cairo_t *c = rk_paint(color, site);
    cairo_set_line_width(c, rk_range(width, 1, 4096, site, "geçersiz çizgi kalınlığı"));
    cairo_move_to(c, rk_coord(x, site), rk_coord(y, site));
    cairo_line_to(c, rk_coord(x2, site), rk_coord(y2, site));
    cairo_stroke(c);
}

static void rk_ui_text(int64_t x, int64_t y, rk_str text, int64_t size, int64_t color, rk_site site) {
    cairo_t *c = rk_paint(color, site);
    if (strlen(text.data) > 16384) rk_fail(site, "çizim metni 16 KiB sınırını aşıyor");
    cairo_select_font_face(c, "DejaVu Sans", CAIRO_FONT_SLANT_NORMAL,
                           size >= 20 ? CAIRO_FONT_WEIGHT_BOLD : CAIRO_FONT_WEIGHT_NORMAL);
    cairo_set_font_size(c, rk_range(size, 1, 512, site, "geçersiz yazı boyutu"));
    cairo_move_to(c, rk_coord(x, site), rk_coord(y, site));
    cairo_show_text(c, text.data);
    cairo_new_path(c);  /* A subsequent arc must not connect to the text cursor. */
}

static void rk_ui_number(int64_t x, int64_t y, int64_t n, int64_t size, int64_t color, rk_site site) {
    char buf[32];
    snprintf(buf, sizeof buf, "%lld", (long long)n);
    rk_ui_text(x, y, (rk_str){buf, NULL}, size, color, site);
}

static int64_t rk_add_control(int64_t x, int64_t y, int64_t w, int64_t h, rk_str caption,
                              bool input, rk_site site) {
    rk_ui_require(site);
    if (rk_ui.count == RK_MAX_CONTROLS) rk_fail(site, "128 bileşen sınırı aşıldı");
    if (x < 0 || y < 0 || x >= rk_ui.width || y >= rk_ui.height ||
        w < 1 || h < 1 || w > rk_ui.width - x || h > rk_ui.height - y)
        rk_fail(site, "bileşen pencere sınırı dışında");
    if (rk_len(caption.data) > 256) rk_fail(site, "bileşen metni 256 karakteri aşıyor");
    rk_control *control = &rk_ui.controls[rk_ui.count++];
    control->input = input;
    GtkWidget *widget = control->widget = input ? gtk_entry_new() :
        gtk_button_new_with_label(caption.data);
    if (input) {
        gtk_entry_set_placeholder_text((GtkEntry *)widget, caption.data);
        gtk_entry_set_max_length((GtkEntry *)widget, 256);
    }
    RK_CONNECT(widget, input ? "activate" : "clicked", rk_on_activate, control);
    gtk_widget_set_size_request(widget, w, h);
    gtk_fixed_put((GtkFixed *)rk_ui.canvas, widget, x, y);
    if (rk_ui.shown) gtk_widget_show_all(widget);
    return rk_ui.count;
}

static int64_t rk_ui_button(int64_t x, int64_t y, int64_t w, int64_t h, rk_str label, rk_site site) {
    return rk_add_control(x, y, w, h, label, false, site);
}

static int64_t rk_ui_input(int64_t x, int64_t y, int64_t w, int64_t h, rk_str hint, rk_site site) {
    return rk_add_control(x, y, w, h, hint, true, site);
}

static rk_control *rk_get_control(int64_t id, bool input, rk_site site) {
    rk_ui_require(site);
    if (id < 1 || id > rk_ui.count) rk_fail(site, "geçersiz bileşen numarası");
    rk_control *c = &rk_ui.controls[id - 1];
    if (input && !c->input) rk_fail(site, "metin alanı bekleniyor");
    return c;
}

static void rk_ui_focus(int64_t id, rk_site site) {
    gtk_widget_grab_focus(rk_get_control(id, false, site)->widget);
}

static bool rk_ui_activated(int64_t id, rk_site site) {
    return rk_get_control(id, false, site)->activated;
}

static rk_str rk_ui_value(int64_t id, rk_site site) {
    GtkWidget *widget = rk_get_control(id, true, site)->widget;
    const char *text = gtk_entry_get_text((GtkEntry *)widget);
    size_t bytes = strlen(text) + 1;
    /* GTK's borrowed buffer may change on the very next call. */
    size_t *refs = rk_resize(NULL, sizeof(size_t) + bytes, site);
    *refs = 1;
    return (rk_str){memcpy(refs + 1, text, bytes), refs};
}

static void rk_ui_set_value(int64_t id, rk_str text, rk_site site) {
    GtkWidget *widget = rk_get_control(id, true, site)->widget;
    if (rk_len(text.data) > 256) rk_fail(site, "metin alanı 256 karakteri aşıyor");
    gtk_entry_set_text((GtkEntry *)widget, text.data);
}

static void rk_ui_primary(int64_t id, rk_site site) {
    rk_control *control = rk_get_control(id, false, site);
    if (control->input) rk_fail(site, "düğme bekleniyor");
    gtk_style_context_add_class(gtk_widget_get_style_context(control->widget), "suggested-action");
}
