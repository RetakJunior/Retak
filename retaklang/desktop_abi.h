/* Linux GTK 3 / Cairo public ABI subset. No library struct is dereferenced.
 * CI also compiles this runtime with the system development headers. */
#ifdef RK_GTK_HEADERS
#include <gtk/gtk.h>
#else
typedef struct _GtkWidget GtkWidget;
typedef struct _GtkWindow GtkWindow;
typedef struct _GtkFixed GtkFixed;
typedef struct _GtkContainer GtkContainer;
typedef struct _GtkEntry GtkEntry;
typedef struct _GtkStyleContext GtkStyleContext;
typedef union _GdkEvent GdkEvent;
typedef struct _cairo cairo_t;
typedef struct _cairo_surface cairo_surface_t;
typedef void (*GCallback)(void);
struct _GClosure;
typedef void (*GClosureNotify)(void *, struct _GClosure *);
enum {
    GTK_WINDOW_TOPLEVEL = 0, GDK_POINTER_MOTION_MASK = 1 << 2,
    GDK_BUTTON_PRESS_MASK = 1 << 8, GDK_BUTTON_RELEASE_MASK = 1 << 9,
    CAIRO_FORMAT_RGB24 = 1, CAIRO_FONT_SLANT_NORMAL = 0,
    CAIRO_FONT_WEIGHT_NORMAL = 0, CAIRO_FONT_WEIGHT_BOLD = 1
};
extern int gtk_init_check(int *, char ***);
extern GtkWidget *gtk_window_new(int);
extern void gtk_window_set_title(GtkWindow *, const char *);
extern void gtk_window_set_resizable(GtkWindow *, int);
extern GtkWidget *gtk_fixed_new(void);
extern void gtk_fixed_put(GtkFixed *, GtkWidget *, int, int);
extern void gtk_container_add(GtkContainer *, GtkWidget *);
extern void gtk_widget_set_size_request(GtkWidget *, int, int);
extern void gtk_widget_add_events(GtkWidget *, int);
extern void gtk_widget_show_all(GtkWidget *);
extern void gtk_widget_destroy(GtkWidget *);
extern void gtk_widget_grab_focus(GtkWidget *);
extern void gtk_widget_queue_draw(GtkWidget *);
extern int gtk_main_iteration_do(int);
extern int gtk_events_pending(void);
extern GtkWidget *gtk_button_new_with_label(const char *);
extern GtkWidget *gtk_entry_new(void);
extern void gtk_entry_set_max_length(GtkEntry *, int);
extern void gtk_entry_set_placeholder_text(GtkEntry *, const char *);
extern void gtk_entry_set_text(GtkEntry *, const char *);
extern const char *gtk_entry_get_text(GtkEntry *);
extern GtkStyleContext *gtk_widget_get_style_context(GtkWidget *);
extern void gtk_style_context_add_class(GtkStyleContext *, const char *);
extern unsigned long g_signal_connect_data(void *, const char *, GCallback, void *,
                                           GClosureNotify, unsigned);
extern int gdk_event_get_keyval(const GdkEvent *, unsigned *);
extern int gdk_event_get_coords(const GdkEvent *, double *, double *);
extern int gdk_event_get_button(const GdkEvent *, unsigned *);
extern unsigned gdk_keyval_to_lower(unsigned);
extern unsigned gdk_keyval_from_name(const char *);
extern cairo_surface_t *cairo_image_surface_create(int, int, int);
extern void cairo_surface_destroy(cairo_surface_t *);
extern cairo_t *cairo_create(cairo_surface_t *);
extern int cairo_status(cairo_t *);
extern void cairo_destroy(cairo_t *);
extern void cairo_set_source_surface(cairo_t *, cairo_surface_t *, double, double);
extern void cairo_set_source_rgb(cairo_t *, double, double, double);
extern void cairo_paint(cairo_t *);
extern void cairo_rectangle(cairo_t *, double, double, double, double);
extern void cairo_arc(cairo_t *, double, double, double, double, double);
extern void cairo_new_path(cairo_t *);
extern void cairo_fill(cairo_t *);
extern void cairo_set_line_width(cairo_t *, double);
extern void cairo_move_to(cairo_t *, double, double);
extern void cairo_line_to(cairo_t *, double, double);
extern void cairo_stroke(cairo_t *);
extern void cairo_select_font_face(cairo_t *, const char *, int, int);
extern void cairo_set_font_size(cairo_t *, double);
extern void cairo_show_text(cairo_t *, const char *);
#endif
