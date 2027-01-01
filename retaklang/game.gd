extends Node
## Retak 0.8 scene host. Subclass to build a scene or handle project events.
signal triggered(event: String)
var flags := {}
var elapsed := 0.0

func _ready():
    set_physics_process(false)
    if OS.has_feature("double"):
        push_error("Retak requires a single-precision Godot build")
        get_tree().quit(1)
        return
    var descriptor := "res://.retak/game.gdextension"
    if not OS.has_feature("editor"):
        descriptor = OS.get_executable_path().get_base_dir().path_join("game.gdextension")
    var status := GDExtensionManager.load_extension(descriptor)
    if not status in [GDExtensionManager.LOAD_STATUS_OK, GDExtensionManager.LOAD_STATUS_ALREADY_LOADED]:
        push_error("Retak library could not be loaded")
        get_tree().quit(1)
        return
    set_physics_process(true)
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 0, 0)

func _physics_process(delta):
    elapsed += delta
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 1, delta)

func contact(other: Node):
    ClassDB.class_call_static("RetakBridge", "dispatch", self, 2, other.get_instance_id())

func _lookup(id):
    var obj = instance_from_id(id) if is_instance_id_valid(id) else null
    if obj is Node and is_ancestor_of(obj) and not obj.is_queued_for_deletion():
        return obj
    return null

func rtk_node(path):
    var obj = get_node_or_null(path)
    if obj and _lookup(obj.get_instance_id()):
        return obj.get_instance_id()
    return null

func rtk_valid(id):
    return _lookup(id) != null

func rtk_named(id, label):
    var obj = _lookup(id)
    return obj.name == label if obj else null

func rtk_time():
    return elapsed

func rtk_down(action):
    return Input.is_action_pressed(action)

func rtk_pressed(action):
    return Input.is_action_just_pressed(action)

func rtk_axis(negative, positive):
    return Input.get_axis(negative, positive)

func rtk_flag(key):
    return flags.get(key, false)

func rtk_set_flag(key, value):
    flags[key] = value
    return true

func rtk_trigger(event):
    triggered.emit(event)
    return true

func rtk_camera(id):
    var obj = _lookup(id)
    if obj is Camera2D or obj is Camera3D:
        obj.make_current()
        return true
    return null

func rtk_on_wall(id):
    var obj = _lookup(id)
    return obj.is_on_wall() if obj is CharacterBody2D or obj is CharacterBody3D else null

func rtk_grounded(id):
    var obj = _lookup(id)
    return obj.is_on_floor() if obj is CharacterBody2D or obj is CharacterBody3D else null

func rtk_position2(id):
    var obj = _lookup(id)
    return obj.position if obj is Node2D else null

func rtk_position3(id):
    var obj = _lookup(id)
    return obj.position if obj is Node3D else null

func rtk_velocity2(id):
    var obj = _lookup(id)
    return obj.velocity if obj is CharacterBody2D else null

func rtk_velocity3(id):
    var obj = _lookup(id)
    return obj.velocity if obj is CharacterBody3D else null

func rtk_place2(id, pos):
    var obj = _lookup(id)
    if obj is Node2D:
        obj.position = pos
        return true
    return null

func rtk_place3(id, pos):
    var obj = _lookup(id)
    if obj is Node3D:
        obj.position = pos
        return true
    return null

func rtk_move2(id, velocity):
    var obj = _lookup(id)
    if obj is CharacterBody2D:
        obj.velocity = velocity
        return obj.move_and_slide()
    return null

func rtk_move3(id, velocity):
    var obj = _lookup(id)
    if obj is CharacterBody3D:
        obj.velocity = velocity
        return obj.move_and_slide()
    return null

func rtk_text(id, message):
    var obj = _lookup(id)
    if obj is Label or obj is Label3D or obj is Button:
        obj.text = message
        return true
    return null

func rtk_animate(id, clip):
    var obj = _lookup(id)
    if obj is AnimationPlayer and obj.has_animation(clip):
        obj.play(clip)
        return true
    if (obj is AnimatedSprite2D or obj is AnimatedSprite3D) and obj.sprite_frames.has_animation(clip):
        obj.play(clip)
        return true
    return null

func rtk_sound(id):
    var obj = _lookup(id)
    if obj is AudioStreamPlayer or obj is AudioStreamPlayer2D or obj is AudioStreamPlayer3D:
        if not obj.stream: return null
        if DisplayServer.get_name() != "headless": obj.play()
        return true
    return null

# Only project-owned JSON values cross the save boundary. The optional hooks
# let a scene validate its checkpoint before anything live is replaced.
func checkpoint():
    return {}

func accepts_checkpoint(_state, _flags):
    return true

func restore_checkpoint(_state):
    pass

func save_path(slot):
    if not slot.is_valid_identifier() or slot.length()>48: return ""
    var prefix = "retak-test-" if "--test" in OS.get_cmdline_user_args() else "retak_"
    return "user://"+prefix+slot+".json"

func read_slot(path):
    if not FileAccess.file_exists(path): return null
    var file = FileAccess.open(path, FileAccess.READ)
    if not file or file.get_length()>1048576: return null
    var json := JSON.new()
    if json.parse(file.get_as_text())!=OK: return null
    var entry = json.data
    if not entry is Dictionary or entry.get("version") != 1: return null
    if not entry.get("flags") is Dictionary or not entry.get("state") is Dictionary: return null
    for value in entry.flags.values():
        if not value is bool: return null
    if not accepts_checkpoint(entry.state,entry.flags): return null
    return entry

func rtk_save_game(slot):
    var path = save_path(slot)
    if path.is_empty(): return false
    var state = checkpoint()
    if not state is Dictionary: return false
    var tmp = path+".tmp"
    var backup = path+".bak"
    var file = FileAccess.open(tmp,FileAccess.WRITE)
    if not file: return false
    file.store_string(JSON.stringify({"version":1,"flags":flags,"state":state}))
    file.close()
    var dir = DirAccess.open("user://")
    if read_slot(tmp)==null:
        dir.remove(tmp)
        return false
    # Never rotate a damaged primary over the last usable backup.
    if read_slot(path)!=null:
        if dir.rename(path,backup)!=OK: return false
    if dir.rename(tmp,path)==OK: return true
    if not FileAccess.file_exists(path) and FileAccess.file_exists(backup):
        dir.rename(backup,path)
    return false

func rtk_load_game(slot):
    var path = save_path(slot)
    if path.is_empty(): return false
    var entry = read_slot(path)
    if entry==null: entry=read_slot(path+".bak")
    if entry==null: return false
    flags.assign(entry.flags)
    restore_checkpoint(entry.state)
    return true
