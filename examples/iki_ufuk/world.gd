extends "res://.retak/host.gd"

const SCALE := 64.0
const ORIGIN := Vector2(576,504)
const BUTTONS := {"jump":JOY_BUTTON_A,"shift_world":JOY_BUTTON_X,
    "enter_mill":JOY_BUTTON_Y,"save":JOY_BUTTON_RIGHT_SHOULDER,
    "load":JOY_BUTTON_LEFT_SHOULDER,"restore":JOY_BUTTON_BACK}
const KEYS := {"enter_mill":[KEY_E],"save":[KEY_F5],"load":[KEY_F9],"restore":[KEY_F8],"left":[KEY_A, KEY_LEFT], "right":[KEY_D, KEY_RIGHT],
    "forward":[KEY_W, KEY_UP], "back":[KEY_S, KEY_DOWN],
    "jump":[KEY_SPACE], "shift_world":[KEY_Q], "restart":[KEY_R]}
var forest := preload("forest.gd").new()
var yard := preload("yard.gd").new()
var flat := CharacterBody2D.new()
var solid := CharacterBody3D.new()
var key := Area2D.new()
var gate := Area3D.new()
var depth := 0.0
var hud := CanvasLayer.new()
var title: Label
var task: Label
var notice: Label
var until := 0.0
var test
var begun := false
var mill := preload("mill.gd").new()
var caught := false

func _ready():
    for action in KEYS:
        if InputMap.has_action(action): continue
        InputMap.add_action(action)
        for code in KEYS[action]:
            var event := InputEventKey.new()
            event.physical_keycode = code
            InputMap.action_add_event(action,event)
    for action in BUTTONS:
        var button := InputEventJoypadButton.new()
        button.button_index = BUTTONS[action]
        InputMap.action_add_event(action,button)
    for action in ["left","right","forward","back"]:
        var axis := InputEventJoypadMotion.new()
        axis.axis = JOY_AXIS_LEFT_X if action in ["left","right"] else JOY_AXIS_LEFT_Y
        axis.axis_value = -1 if action in ["left","forward"] else 1
        InputMap.action_add_event(action,axis)
    forest.name = "Forest"
    yard.name = "Yard"
    add_child(forest)
    add_child(yard)
    build_forest()
    build_yard()
    add_child(mill)
    mill.setup(self)
    hud.name = "HUD"
    make_hud()
    notice.name = "Notice"
    var fx = preload("effects.gd").new()
    fx.name = "FX"
    add_child(fx)
    triggered.connect(on_event)
    reset()
    super()
    begun = true
    if "--test" in OS.get_cmdline_user_args():
        test = preload("playtest.gd").new()
        test.world = self
        add_child(test)

func shape2(body, size, offset = Vector2.ZERO):
    var collider := CollisionShape2D.new()
    collider.shape = RectangleShape2D.new()
    collider.shape.size = size
    collider.position = offset
    body.add_child(collider)

func shape3(body, size, offset = Vector3.ZERO):
    var collider := CollisionShape3D.new()
    collider.shape = BoxShape3D.new()
    collider.shape.size = size
    collider.position = offset
    body.add_child(collider)

func platform2(x,top,width,height,visible_ledge=true):
    var body := StaticBody2D.new()
    body.position = ORIGIN+Vector2(x, height/2.0-top)*SCALE
    shape2(body,Vector2(width,height)*SCALE)
    forest.add_child(body)
    if visible_ledge:
        forest.platforms.append(Vector4(body.position.x,ORIGIN.y-top*SCALE,width*SCALE,height*SCALE))

func build_forest():
    var camera := Camera2D.new()
    camera.name = "View"
    camera.position = Vector2(576,324)
    forest.add_child(camera)
    platform2(-3.5,0,11,3)
    platform2(6.5,0,5,3)
    platform2(-4.5,1.15,2.3,0.46)
    platform2(-1.25,2.25,2.45,0.46)
    platform2(-9.4,8,1,12,false)
    platform2(9.4,8,1,12,false)
    flat.name = "Fox"
    flat.collision_layer = 2
    shape2(flat,Vector2(40,52),Vector2(0,-26))
    flat.add_child(preload("fox.gd").new())
    forest.add_child(flat)
    key.name = "Key"
    key.collision_mask = 2
    key.collision_layer = 0
    key.position = ORIGIN+Vector2(-1.25,-3)*SCALE
    shape2(key,Vector2(44,54))
    key.body_entered.connect(func(body):
        if body == flat and not flags.get("courtyard",false): contact(key))
    key.draw.connect(func():
        key.draw_circle(Vector2.ZERO,40,Color("fff19438"))
        key.draw_circle(Vector2(-10,0),12,Color("833243"),false,13)
        key.draw_rect(Rect2(0,-7,27,14),Color("833243"))
        key.draw_rect(Rect2(2,0,25,15),Color("833243"))
        key.draw_circle(Vector2(-10,0),12,Color("ffdb51"),false,7)
        for rect in [Rect2(0,-4,24,8), Rect2(16,3,8,9), Rect2(5,3,6,7)]:
            key.draw_rect(rect,Color("ffda4c"))
        key.draw_circle(Vector2(-14,-9),4,Color("fff5bc")))
    forest.add_child(key)

func platform3(pos,size,show_block=true):
    var body := StaticBody3D.new()
    body.position = pos
    shape3(body,size)
    yard.add_child(body)
    if show_block:
        yard.block(body,Vector3(0,-0.1,0),size-Vector3(0,0.2,0),"523854")
        yard.block(body,Vector3(0,size.y*0.5-0.1,0),Vector3(size.x,0.2,size.z),"498a73")

func build_yard():
    yard.landscape()
    platform3(Vector3(0,-1,0),Vector3(18,2,8))
    for p in [Vector3(-4.5,1.15,2.3),Vector3(-1.25,2.25,2.45)]:
        platform3(Vector3(p.x,p.y-0.23,0),Vector3(p.z,0.46,1.8))
    for side in [-1,1]:
        platform3(Vector3(side*9.4,3,0), Vector3(1,9,9),false)
        platform3(Vector3(0,3,side*4.5), Vector3(18,9,1),false)
    solid.name = "Fox"
    solid.collision_layer = 2
    shape3(solid,Vector3(0.625,0.8125,0.625),Vector3(0,0.40625,0))
    yard.make_fox(solid)
    yard.add_child(solid)
    gate.name = "Gate"
    gate.position = Vector3(6,1,-2.45)
    gate.collision_mask = 2
    gate.collision_layer = 0
    shape3(gate,Vector3(1.9,2,1.1))
    gate.body_entered.connect(func(body):
        if body == solid and flags.get("courtyard",false): contact(gate))
    yard.add_child(gate)
    platform3(Vector3(6,1.3,-2.78),Vector3(2.9,2.6,0.25),false)
    yard.get_child(-1).name = "Barrier"

func make_label(pos, size, color):
    var label := Label.new()
    label.position = pos
    label.add_theme_font_size_override("font_size",size)
    label.add_theme_color_override("font_color",Color(color))
    label.add_theme_color_override("font_outline_color",Color("15162ecf"))
    label.add_theme_constant_override("outline_size",6)
    hud.add_child(label)
    return label

func make_hud():
    add_child(hud)
    title = make_label(Vector2(34,24),24,"fff0c1")
    task = make_label(Vector2(35,61),18,"ffffff")
    notice = make_label(Vector2(0,114),21,"ffe68f")
    notice.size.x = 1152
    notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    var controls = make_label(Vector2(0,589),18,"fff3d9")
    controls.size.x = 1152
    controls.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    controls.text = "WASD   Hareket      BOŞLUK   Zıpla      Q   Boyut      F5   Kaydet      F9   Yükle      F8   Kontrol noktası      R   Baştan"
    controls.add_theme_font_size_override("font_size",16)

func reset():
    flags.clear()
    mill.power(false)
    mill.time = 0
    mill.water = 470
    caught = false
    depth = 0
    key.visible = true
    yard.door.position.y = 0
    yard.get_node("Barrier").collision_layer = 1
    respawn()

func respawn():
    flat.position = ORIGIN+Vector2(-7,0)*SCALE
    solid.position = Vector3(-7,0,0)
    flat.velocity = Vector2.ZERO
    solid.velocity = Vector3.ZERO
    depth = 0
    activate(false)

func activate(is3):
    notice.text = ""
    flags.courtyard = is3
    forest.visible = not is3
    mill.active(not is3 and flags.get("mill",false))
    yard.visible = is3
    forest.get_node("View").enabled = not is3
    if is3: yard.get_node("View").make_current()
    flat.collision_layer = 0 if is3 else 2
    solid.collision_layer = 2 if is3 else 0
    title.text = "İKİ UFUK    /    " + ("3D   •   Avlu" if is3 else "2D   •   Orman")
    task.text = "Ormandaki altın anahtarı bul."
    if flags.get("taken",false): task.text = "Anahtar sende. Avludaki kapıya ulaş."
    if flags.get("open",false): task.text = "Kapı açık. E veya Y ile su değirmenine geç."
    if flags.get("mill",false):
        if not is3: title.text = "İKİ UFUK    /    2D   •   Değirmen"
        task.text = "Bekçiyi atlat ve değirmenin sağındaki kolu indir."
        if flags.get("power",false): task.text = "İkinci ışık yandı. Değirmen çalışıyor!"

func tell(text):
    notice.text = text
    until = elapsed + 1.8

func on_event(event):
    match event:
        "quit": get_tree().quit()
        "reset": reset()
        "save_failed": tell("Kayıt yazılamadı.")
        "load_failed": tell("Geçerli kayıt bulunamadı.")
        "saved": tell("Oyun kaydedildi.")
        "loaded": tell("Kayıt yüklendi.")
        "mill":
            flags.mill = true
            respawn()
            tell("Su değirmeni")
        "caught": caught = true
        "power":
            mill.power(true)
            task.text = "İkinci ışık yandı. Değirmen çalışıyor!"
            tell("Su seviyesi düştü!")
        "respawn":
            respawn()
            tell("Tekrar dene!")
        "shift": switch_world()
        "pickup":
            key.visible = false
            task.text = "Anahtar sende. Avludaki kapıya ulaş."
            tell("Anahtarı aldın!   Q   ile avluya geç.")
        "locked": tell("Kapı kilitli. Anahtar ormanda.")
        "unlock":
            yard.get_node("Barrier").set_deferred("collision_layer",0)
            task.text = "Kapı açık. E veya Y ile su değirmenine geç."
            tell("İlk ışığı uyandırdın!")

func _physics_process(delta):
    if not begun: return
    if caught:
        caught = false
        respawn()
        tell("Bekçi seni gördü. Üzerinden zıpla!")
    super(delta)
    if elapsed > until: notice.text = ""
    if flags.courtyard:
        yard.animate(solid,elapsed)
        if flags.get("open",false):
            yard.door.position.y = move_toward(yard.door.position.y,-2.7,delta*3.5)
    else:
        key.rotation = sin(elapsed*2)*0.15

# Test the target shape without moving either character. Both worlds use
# the same fixed time step and gravity. The first hit must be a floor.
func safe(body, pos, speed, grounded):
    var is3 := body is CharacterBody3D
    var up = Vector3.UP if is3 else Vector2.UP
    var unit = 1.0 if is3 else SCALE
    var xf = body.global_transform
    xf.origin = pos + up*0.005*unit
    var hit = KinematicCollision3D.new() if is3 else KinematicCollision2D.new()
    var margin = 0.001*unit
    if body.test_move(xf,up*0.0001*unit,hit,margin,true): return false
    var dt = 1.0 / Engine.physics_ticks_per_second
    for i in range(1 if grounded else Engine.physics_ticks_per_second*3):
        speed -= up*21.0*unit*dt
        var motion = -up*0.025*unit if grounded else speed*dt
        if body.test_move(xf,motion,hit,margin,true):
            return hit.get_normal().dot(up)>0.9 and motion.dot(up)<0
        xf.origin += motion
    return false

func switch_world():
    if flags.courtyard:
        var pos := ORIGIN + Vector2(solid.position.x,-solid.position.y)*SCALE
        var speed := Vector2(solid.velocity.x,-solid.velocity.y)*SCALE
        if safe(flat,pos,speed,solid.is_on_floor()):
            depth = solid.position.z
            flat.position = pos
            flat.velocity = speed
            activate(false)
            return
    else:
        var pos := Vector3((flat.position.x-ORIGIN.x)/SCALE,(ORIGIN.y-flat.position.y)/SCALE,depth)
        var speed := Vector3(flat.velocity.x,-flat.velocity.y,0)/SCALE
        if safe(solid,pos,speed,flat.is_on_floor()):
            solid.position = pos
            solid.velocity = speed
            activate(true)
            return
    tell("Güvenli geçiş yok")

func checkpoint():
    var p := solid.position if flags.courtyard else Vector3(
        (flat.position.x-ORIGIN.x)/SCALE,(ORIGIN.y-flat.position.y)/SCALE,depth)
    return {"x":p.x,"y":p.y,"z":p.z,"time":mill.time}

func accepts_checkpoint(state, saved):
    if not saved.has("courtyard"): return false
    for field in ["x","y","z","time"]:
        if not (state.get(field) is float or state.get(field) is int): return false
        if not is_finite(state[field]): return false
    if saved.get("open",false) and (saved.get("key",false) or not saved.get("taken",false)): return false
    if saved.get("power",false) and not saved.get("mill",false): return false
    if saved.get("mill",false) and not saved.get("open",false): return false
    return abs(state.x)<10 and abs(state.z)<5 and state.y>-5 and state.y<12 and state.time>=0

func restore_checkpoint(state):
    caught = false
    key.visible = not flags.get("taken",false)
    var unlocked = flags.get("open",false)
    yard.door.position.y = -2.7 if unlocked else 0.0
    yard.get_node("Barrier").collision_layer = 0 if unlocked else 1
    mill.time = state.time
    mill.power(flags.get("power",false))
    mill.water = 551 if mill.turning else 470
    depth = state.z
    flat.velocity = Vector2.ZERO
    solid.velocity = Vector3.ZERO
    var pos = Vector3(state.x,state.y,state.z)
    var pixel = ORIGIN+Vector2(pos.x,-pos.y)*SCALE
    activate(flags.courtyard)
    if flags.courtyard and safe(solid,pos,Vector3.ZERO,true):
        solid.position = pos
    elif not flags.courtyard and safe(flat,pixel,Vector2.ZERO,true):
        flat.position = pixel
    else:
        respawn()
        tell("Güvenli başlangıç noktasına dönüldü.")
