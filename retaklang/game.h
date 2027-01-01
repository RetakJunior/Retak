/* Godot 4.4 GDExtension, official single-precision x86_64 builds.
 * Keep Godot's opaque values aligned, and never retain a borrowed Variant. */
#include <math.h>
#include <float.h>
typedef struct { double f0, f1; } rk_vec2;
typedef struct { double f0, f1, f2; } rk_vec3;
typedef union { max_align_t align; unsigned char bytes[40]; } rk_variant;
typedef GDExtensionVariantType rk_kind;
#define GD(t) GDEXTENSION_VARIANT_TYPE_##t

static GDExtensionInterfaceVariantCall invoke;
static GDExtensionInterfaceVariantGetType kind;
static GDExtensionInterfaceVariantDestroy destroy;
static GDExtensionInterfaceGetVariantFromTypeConstructor pack;
static GDExtensionInterfaceGetVariantToTypeConstructor unpack;
static GDExtensionInterfaceVariantGetPtrDestructor drop;
static GDExtensionInterfaceStringNameNewWithLatin1Chars make_name;
static GDExtensionInterfaceStringNewWithUtf8Chars make_string;
static GDExtensionInterfaceClassdbRegisterExtensionClass4 register_class;
static GDExtensionInterfaceClassdbRegisterExtensionClassMethod register_method;
static GDExtensionInterfaceClassdbUnregisterExtensionClass unregister_class;
static GDExtensionClassLibraryPtr library;
static rk_variant class_name;
static void *host;
static size_t rk_game_budget;
static void (*rk_start)(size_t);
static void (*rk_physics)(size_t, double);
static void (*rk_contact)(size_t, int64_t);
static void rk_bind(void);

static void rk_require(rk_variant *v, rk_kind type, rk_site line) {
    if (kind(v) != type) rk_fail(line, "Godot dönüş tipi geçersiz");
}

static void rk_put_node(rk_variant *v, int64_t id, rk_site line) {
    pack(GD(INT))(v, &id);
}

static void rk_put_str(rk_variant *v, rk_str text, rk_site line) {
    rk_variant s;
    make_string(&s, text.data);
    pack(GD(STRING))(v, &s);
    drop(GD(STRING))(&s);
}

static void rk_put_bool(rk_variant *v, bool value, rk_site line) {
    GDExtensionBool b = value;
    pack(GD(BOOL))(v, &b);
}

static float rk_coord(double x, rk_site line) {
    if (!isfinite(x) || fabs(x) > FLT_MAX) rk_fail(line, "vektör bileşeni sınır dışında");
    return (float)x;
}

static void rk_put_vec2(rk_variant *v, rk_vec2 x, rk_site line) {
    float data[6] = {rk_coord(x.f0,line), rk_coord(x.f1,line)};
    pack(GD(VECTOR2))(v, data);
}

static void rk_put_vec3(rk_variant *v, rk_vec3 x, rk_site line) {
    float data[6] = {rk_coord(x.f0,line), rk_coord(x.f1,line), rk_coord(x.f2,line)};
    pack(GD(VECTOR3))(v, data);
}

static rk_vec2 rk_get_vec2(rk_variant *v, rk_site line) {
    rk_require(v, GD(VECTOR2), line);
    float data[6];
    unpack(GD(VECTOR2))(data, v);
    return (rk_vec2){data[0], data[1]};
}

static rk_vec3 rk_get_vec3(rk_variant *v, rk_site line) {
    rk_require(v, GD(VECTOR3), line);
    float data[6];
    unpack(GD(VECTOR3))(data, v);
    return (rk_vec3){data[0], data[1], data[2]};
}

static int64_t rk_get_node(rk_variant *v, rk_site line) {
    rk_require(v, GD(INT), line);
    int64_t id;
    unpack(GD(INT))(&id, v);
    return id;
}

static bool rk_get_bool(rk_variant *v, rk_site line) {
    rk_require(v, GD(BOOL), line);
    GDExtensionBool b;
    unpack(GD(BOOL))(&b, v);
    return b;
}

static double rk_get_real(rk_variant *v, rk_site line) {
    rk_require(v, GD(FLOAT), line);
    double x;
    unpack(GD(FLOAT))(&x, v);
    return x;
}

static void rk_invoke(const char *method, rk_variant *args, int count,
                      rk_variant *out, rk_site site) {
    rk_variant name;
    make_name(&name, method, false);
    GDExtensionCallError error = {0};
    const void *refs[] = {&args[0], &args[1]};
    invoke(host, &name, refs, count, out, &error);
    drop(GD(STRING_NAME))(&name);
    for (int i = 0; i < count; i++) destroy(&args[i]);
    if (error.error) rk_fail(site, "Godot çağrısı başarısız");
    if (kind(out) == GD(NIL))
        rk_fail(site, "sahne nesnesi silinmiş, eksik veya yanlış tipte");
}

/* The script dispatches on the physics thread. A synchronous nested call
 * would bypass Retak's per-callback recursion budget. */
static void dispatch(void *data, void *instance, const void *const *args,
                     GDExtensionInt n, void *out, GDExtensionCallError *err) {
    err->error = GDEXTENSION_CALL_ERROR_INVALID_METHOD;
    if (host || n != 3 || kind(args[0]) != GD(OBJECT) || kind(args[1]) != GD(INT)) return;
    int64_t event;
    unpack(GD(INT))(&event, (void *)args[1]);
    host = (void *)args[0];
    if (event == 0) {
        if (rk_start) rk_start(rk_game_budget);
    } else if (event == 1 && kind(args[2]) == GD(FLOAT)) {
        double dt;
        unpack(GD(FLOAT))(&dt, (void *)args[2]);
        rk_physics(rk_game_budget, dt);
    } else if (event == 2 && kind(args[2]) == GD(INT)) {
        int64_t id;
        unpack(GD(INT))(&id, (void *)args[2]);
        if (rk_contact) rk_contact(rk_game_budget, id);
    } else {
        host = NULL;
        return;
    }
    host = NULL;
    err->error = GDEXTENSION_CALL_OK;
}

static void scene_init(void *data, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    rk_variant parent, method;
    make_name(&class_name, "RetakBridge", false);
    make_name(&parent, "Object", false);
    make_name(&method, "dispatch", false);
    GDExtensionClassCreationInfo4 info = {.is_abstract = true, .is_exposed = true};
    register_class(library, &class_name, &parent, &info);
    GDExtensionClassMethodInfo fn = {
        .name = &method, .call_func = dispatch,
        .method_flags = GDEXTENSION_METHOD_FLAG_STATIC | GDEXTENSION_METHOD_FLAG_VARARG
    };
    register_method(library, &class_name, &fn);
    drop(GD(STRING_NAME))(&parent);
    drop(GD(STRING_NAME))(&method);
}

static void scene_finish(void *data, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
    unregister_class(library, &class_name);
    drop(GD(STRING_NAME))(&class_name);
}

#ifdef _WIN32
__declspec(dllexport)
#else
__attribute__((visibility("default")))
#endif
GDExtensionBool retak_init(GDExtensionInterfaceGetProcAddress get,
                         GDExtensionClassLibraryPtr lib, GDExtensionInitialization *init) {
    library = lib;
#define LOAD(var, name) if (!(var = (__typeof__(var))get(#name))) return false
    LOAD(invoke, variant_call);
    LOAD(kind, variant_get_type);
    LOAD(destroy, variant_destroy);
    LOAD(pack, get_variant_from_type_constructor);
    LOAD(unpack, get_variant_to_type_constructor);
    LOAD(drop, variant_get_ptr_destructor);
    LOAD(make_name, string_name_new_with_latin1_chars);
    LOAD(make_string, string_new_with_utf8_chars);
    LOAD(register_class, classdb_register_extension_class4);
    LOAD(register_method, classdb_register_extension_class_method);
    LOAD(unregister_class, classdb_unregister_extension_class);
#undef LOAD
    rk_bind();
    init->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    init->initialize = scene_init;
    init->deinitialize = scene_finish;
    init->userdata = NULL;
    return true;
}
